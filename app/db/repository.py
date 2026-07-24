"""
-------------------------------------------------------
PostgreSQL repository helpers for music catalog data
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
from __future__ import annotations
import os
from pydantic import BaseModel
from sqlmodel import SQLModel
from functools import lru_cache
from typing import Any, Mapping, Optional
from uuid import UUID
from psycopg2.extras import Json, RealDictCursor, register_uuid
from .conn import get_postgres_conn, get_postgres_engine, get_s3_client
from .schema import Artist, Song, Playlist
from app.utils.logger import get_logger
from botocore.exceptions import ClientError
from app.utils.song_ordering import next_position, position_between, InsertionError

# Constants
logger = get_logger(__name__, "info")
register_uuid()
POST_DB = os.getenv("POSTGRES_DB", "music_catalog")
S3_BUCKET_NAME = "music-catalog"


class AccessDeniedError(Exception):
    """
    -------------------------------------------------------
    Custom exception raised when a user is denied access to a resource.
    -------------------------------------------------------
    """
    pass 

def _normalize_uuid(value: Any) -> UUID:
    """
    -------------------------------------------------------
    Normalizes a value to a UUID object.
    -------------------------------------------------------
    Parameters:
        value - The value to normalize (Any)
    Returns:
        uuid - The normalized UUID object (UUID)
    -------------------------------------------------------
    """
    return value if isinstance(value, UUID) else UUID(str(value))


def _normalize_text(value: Any) -> str:
    """
    -------------------------------------------------------
    Normalizes a value to a string.
    -------------------------------------------------------
    Parameters:
        value - The value to normalize (Any)
    Returns:
        text - The normalized string (str)
    -------------------------------------------------------
    """
    if value is None:
        return ""
    return str(value).strip()


def _normalize_uuid_list(values: Any) -> list[UUID]:
    """
    -------------------------------------------------------
    Normalizes a list of values to a list of UUID objects.
    -------------------------------------------------------
    Parameters:
        values - The list of values to normalize (Any)
    Returns:
        uuids - The normalized list of UUID objects (list[UUID])
    -------------------------------------------------------
    """
    if not values:
        return []
    return [_normalize_uuid(value) for value in values]


def _run(query: str, params: Optional[Mapping[str, Any]] = None) -> None:
    """
    -------------------------------------------------------
    Executes a query without returning any results.
    -------------------------------------------------------
    Parameters:
        query - The SQL query to execute (str)
        params - The parameters for the SQL query (Mapping[str, Any], optional)
    -------------------------------------------------------
    """
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
        conn.commit()
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def _upsert_one(
    query: str, params: Optional[Mapping[str, Any]] = None
) -> Optional[dict[str, Any]]:
    """
    -------------------------------------------------------
    Upserts a single row into the database.
    -------------------------------------------------------
    Parameters:
       query - The SQL query to execute (str)
       params - The parameters for the SQL query (Mapping[str, Any], optional)
    Returns:
       row - The updated or inserted row (dict[str, Any])
    -------------------------------------------------------
    """
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)
            row = cursor.fetchone()
            conn.commit()
            return dict(row) if row else {}
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def _fetch_one(
    query: str, params: Optional[Mapping[str, Any]] = None
) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Fetches a single row from the database.
    -------------------------------------------------------
    Parameters:
       query - The SQL query to execute (str)
       params - The parameters for the SQL query (Mapping[str, Any], optional)
    Returns:
       row - The fetched row (dict[str, Any])
    -------------------------------------------------------
    """
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)
            row = cursor.fetchone()
            conn.commit()
            return dict(row) if row else {}
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def _fetch_all(
    query: str, params: Optional[Mapping[str, Any]] = None
) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all rows from the database.
    -------------------------------------------------------
    Parameters:
       query - The SQL query to execute (str)
       params - The parameters for the SQL query (Mapping[str, Any], optional)
    Returns:
       rows - The fetched rows (list[dict[str, Any]])
    -------------------------------------------------------
    """
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.commit()
            return [dict(row) for row in rows] if rows else []
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def ensure_table_exists(model: BaseModel) -> None:
    """
    -------------------------------------------------------
    Ensures that the table for the given model exists in the database.
    -------------------------------------------------------
    Parameters:
       model - The SQLAlchemy model for which to ensure table existence (BaseModel)
    -------------------------------------------------------
    """
    logger.info(f"Validating table for model {model.__name__} exists in the database.")
    SQLModel.metadata.create_all(
        get_postgres_engine(POST_DB), tables=[model.__table__], checkfirst=True
    )


@lru_cache(maxsize=512)
def get_artist(
    username: Optional[str] = None, artist_id: Optional[UUID] = None
) -> Optional[Artist]:
    """
    -------------------------------------------------------
    Fetches an artist from the database by username or ID.
    -------------------------------------------------------
    Parameters:
       username - The username of the artist to fetch (str, optional)
       artist_id - The ID of the artist to fetch (UUID, optional)
    Returns:
       artist - The fetched artist (Artist)
    -------------------------------------------------------
    """
    assert username or artist_id, "Either username or artist_id must be provided"
    if (username is None) == (artist_id is None):
        raise ValueError("Provide either username or artist_id, not both.")

    if username:
        username = _normalize_text(username)
        query = "SELECT * FROM artists WHERE username = %(username)s"
        params = {"username": username}
    else:
        artist_id = _normalize_uuid(artist_id)
        query = "SELECT * FROM artists WHERE person_id = %(artist_id)s"
        params = {"artist_id": artist_id}
    logger.debug(f"Fetching artist with query: {query} and params: {params}")
    row = _fetch_one(query, params)
    return Artist(**row) if row else None


@lru_cache(maxsize=512)
def get_playlist(
    playlist_id: Optional[UUID] = None, name: Optional[str] = None
) -> Optional[Playlist]:
    """
    -------------------------------------------------------
    Fetches an album from the database by ID or name.
    -------------------------------------------------------
    Parameters:
       playlist_id - The ID of the playlist to fetch (UUID, optional)
       name - The name of the playlist to fetch (str, optional)
    Returns:
       playlist - The fetched playlist (Playlist)
    -------------------------------------------------------
    """
    assert playlist_id or name, "Either playlist_id or name must be provided"
    if (playlist_id is None) == (name is None):
        raise ValueError("Provide either playlist_id or name, not both.")

    if playlist_id:
        playlist_id = _normalize_uuid(playlist_id)
        query = "SELECT * FROM playlists WHERE playlist_id = %(playlist_id)s LIMIT 1"
        params = {"playlist_id": playlist_id}
    else:
        name = _normalize_text(name)
        query = "SELECT * FROM playlists WHERE name = %(name)s LIMIT 1"
        params = {"name": name}
    logger.debug(f"Fetching playlist with query: {query} and params: {params}")
    row = _fetch_one(query, params)
    return Playlist(**row) if row else None


def get_playlist_db(
    user_id, user_role, playlist_id: UUID | None = None, playlist_name: str | None = None
) -> Optional[Playlist]:
    """
    -------------------------------------------------------
    Fetches a playlist from the database by ID.
    -------------------------------------------------------
    Parameters:
       playlist_id - The ID of the playlist to fetch (UUID)
       playlist_name - The name of the playlist to fetch (str)
    Returns:
       playlist - The fetched playlist (Playlist)
    -------------------------------------------------------
    """
    assert (
        playlist_id or playlist_name
    ), "Either playlist_id or playlist_name must be provided"
    if (playlist_id is None) == (playlist_name is None):
        raise ValueError("Provide either playlist_id or playlist_name, not both.")

    if playlist_id:
        playlist_id = _normalize_uuid(playlist_id)
        query = "SELECT * FROM playlists WHERE playlist_id = %(playlist_id)s"
        params = {"playlist_id": playlist_id}
    else:
        playlist_name = _normalize_text(playlist_name)
        query = "SELECT * FROM playlists WHERE name = %(playlist_name)s"
        params = {"playlist_name": playlist_name}
    logger.debug(f"Fetching playlist with query: {query} and params: {params}")
    row = _fetch_one(query, params)
    if row:
        playlist = Playlist(**row)
        if user_role != "admin" and (user_id not in playlist.user_ids or not playlist.public):
            logger.warning(
                f"Access denied for user {user_id} to playlist {playlist.playlist_id}"
            )
            raise AccessDeniedError(
                f"User {user_id} does not have access to playlist {playlist.playlist_id}"
            )
        return playlist
    return None


@lru_cache(maxsize=1024)
def get_song(
    song_id: Optional[UUID | str] = None, title: Optional[str] = None
) -> Optional[Song]:
    """
    -------------------------------------------------------
    Fetches a song from the database by ID or title.
    -------------------------------------------------------
    Parameters:
       song_id - The ID of the song to fetch (UUID, optional)
       title - The title of the song to fetch (str, optional)
    Returns:
       song - The fetched song (Song)
    -------------------------------------------------------
    """
    assert song_id or title, "Either song_id or title must be provided"
    if (song_id is None) == (title is None):
        raise ValueError("Provide either song_id or title, not both.")

    if song_id:
        song_id = _normalize_uuid(song_id)
        query = "SELECT * FROM songs WHERE song_id = %(song_id)s"
        params = {"song_id": song_id}
    else:
        title = _normalize_text(title)
        query = "SELECT * FROM songs WHERE title = %(title)s"
        params = {"title": title}
    logger.debug(f"Fetching song with query: {query} and params: {params}")
    row = _fetch_one(query, params)
    return Song(**row) if row else None


def get_all_embeddings() -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all embeddings from the database.
    -------------------------------------------------------
    Returns:
       embeddings - The fetched embeddings (list[dict[str, Any]])
    -------------------------------------------------------
    """
    query = "SELECT * FROM embeddings"
    logger.debug(f"Fetching all embeddings with query: {query}")
    rows = _fetch_all(query)
    return rows if rows else []


@lru_cache(maxsize=1024)
def get_songs_by_artist(
    artist_id: UUID | None = None, user_name: str | None = None
) -> list[Song]:
    """
    -------------------------------------------------------
    Fetches all songs by a given artist from the database.
    -------------------------------------------------------
    Parameters:
       artist_id - The ID of the artist (UUID)
    Returns:
       songs - The fetched songs (list[Song])
    -------------------------------------------------------
    """
    assert artist_id or user_name, "Either artist_id or user_name must be provided"
    if (artist_id is None) == (user_name is None):
        raise ValueError("Provide either artist_id or user_name, not both.")

    if user_name:
        artist = get_artist(username=user_name)
        if not artist:
            logger.warning(f"No artist found with username: {user_name}")
            return []
        artist_id = artist.person_id
    artist_id = _normalize_uuid(artist_id)
    query = "SELECT * FROM songs WHERE %(artist_id)s = ANY(artist_ids)"
    params = {"artist_id": artist_id}
    logger.debug(f"Fetching songs by artist with query: {query} and params: {params}")
    rows = _fetch_all(query, params)
    return [Song(**row) for row in rows] if rows else []


def insert_artist(artist: Artist) -> Optional[Artist]:
    """
    -------------------------------------------------------
    Inserts or updates an artist in the database.
    -------------------------------------------------------
    Parameters:
       artist - The artist to insert or update (Artist)
    Returns:
       artist - The inserted or updated artist (Artist)
    -------------------------------------------------------
    """

    artist_id = _normalize_uuid(artist.person_id)
    username = _normalize_text(artist.username)
    name = _normalize_text(artist.name)
    is_band = bool(artist.is_band)

    logger.info(f"Inserting/updating artist : {name}")
    row = _upsert_one(
        """
        INSERT INTO artists (person_id, username, name, is_band, created_at, updated_at)
        VALUES (%(person_id)s, %(username)s, %(name)s, %(is_band)s, NOW(), NOW())
        ON CONFLICT (username) DO UPDATE SET
            username = EXCLUDED.username,
            name = EXCLUDED.name,
            is_band = EXCLUDED.is_band,
            updated_at = NOW()
        RETURNING *
        """,
        {
            "person_id": artist_id,
            "username": username,
            "name": name,
            "is_band": is_band,
        },
    )
    logger.info(
        "Clearing cache for get_artist to ensure fresh data is fetched next time."
    )
    get_artist.cache_clear()  # Clear the cache for get_artist to ensure fresh data is fetched next time
    return Artist(**row) if row else None



def _upsert_playlist(playlist: Playlist, is_album: bool) -> Optional[Playlist]:
    """
    -------------------------------------------------------
    Inserts or updates a playlist in the database.
    -------------------------------------------------------
    Parameters:
       playlist - The playlist to insert or update (Playlist)
    Returns:
       playlist - The inserted or updated playlist (Playlist)
    -------------------------------------------------------
    """

    album_id = _normalize_uuid(playlist.playlist_id)
    name = _normalize_text(playlist.name)
    description = _normalize_text(playlist.description) if playlist.description else None
    user_ids = _normalize_uuid_list(playlist.user_ids)
    public = True

    logger.info(f"Inserting/updating {'album' if is_album else 'playlist'} : {name}")
    row = _upsert_one(
        """
        INSERT INTO playlists (playlist_id, name, description, user_ids, is_album, public, created_at, updated_at)
        VALUES (%(playlist_id)s, %(name)s, %(description)s, %(user_ids)s, %(is_album)s, %(public)s, NOW(), NOW())
        ON CONFLICT (playlist_id) DO UPDATE SET
            name = EXCLUDED.name,
            description = EXCLUDED.description,
            user_ids = EXCLUDED.user_ids,
            is_album = EXCLUDED.is_album,
            public = EXCLUDED.public,
            updated_at = NOW()
        RETURNING *
        """,
        {
            "playlist_id": album_id,
            "name": name,
            "description": description,
            "user_ids": user_ids,
            "is_album": is_album,
            "public": public,
        },
    )
    logger.info(
        "Clearing cache for get_playlist to ensure fresh data is fetched next time."
    )
    get_playlist.cache_clear()  # Clear the cache for get_playlist to ensure fresh data is fetched next time
    return Playlist(**row) if row else None


def insert_song(song: Song, audio_embedding: list[float]) -> Optional[Song]:
    """
    -------------------------------------------------------
    Inserts or updates a song in the database.
    -------------------------------------------------------
    Parameters:
       song - The song to insert or update (Song)
       audio_embedding - The audio embedding for the song (list of float)
    Returns:
       song - The inserted or updated song (Song)
    -------------------------------------------------------
    """

    song_id = _normalize_uuid(song.song_id)
    title = _normalize_text(song.title)
    artist_ids = _normalize_uuid_list(song.artist_ids)
    metadata = Json(song.meta.model_dump()) if song.meta else None

    logger.info(
        f"Inserting/updating song : {title}, m {song.meta.album if metadata else 'No Album'}"
    )
    row = _upsert_one(
        """
        INSERT INTO songs (song_id, title, artist_ids, meta, created_at, updated_at)
        VALUES (%(song_id)s, %(title)s, %(artist_ids)s, %(metadata)s, NOW(), NOW())
        ON CONFLICT (song_id) DO UPDATE SET
            title = EXCLUDED.title,
            artist_ids = EXCLUDED.artist_ids,
            meta = EXCLUDED.meta,
            updated_at = NOW()
        RETURNING *
        """,
        {
            "song_id": song_id,
            "title": title,
            "artist_ids": artist_ids,
            "metadata": metadata,
        },
    )
    logger.info(
        "Clearing cache for get_song to ensure fresh data is fetched next time."
    )
    get_song.cache_clear()  # Clear the cache for get_song to ensure fresh data is

    # Store the audio embedding in a separate table for embeddings
    logger.info(f"Storing audio embedding for song : {title}, {song_id}")
    _upsert_one(
        """
        INSERT INTO embeddings (song_id, model, vector)
        VALUES (%(song_id)s, %(model)s, %(vector)s)
        ON CONFLICT (song_id, model) DO NOTHING
        RETURNING *
        """,
        {
            "song_id": song_id,
            "model": "mert",
            "vector": audio_embedding,
        },
    )
    return Song(**row) if row else None


def add_song_to_playlist(
    user_id, user_role,
    song_id: UUID, playlist_id: UUID, position: Optional[int] = None
) -> bool:
    """
    -------------------------------------------------------
    Adds a song to a playlist in the database.
    -------------------------------------------------------
    Parameters:
       user_id - The ID of the user adding the song (UUID)
       user_role - The role of the user adding the song (str)
       song_id - The ID of the song to add (UUID)
       playlist_id - The ID of the playlist to add the song to (UUID)
       position - The position of the song in the playlist (int, optional)
    Returns:
         success - True if the song was added successfully, False otherwise (bool)

    -------------------------------------------------------
    """
    song_id = _normalize_uuid(song_id)
    playlist_id = _normalize_uuid(playlist_id)
    position = position if position is not None else None
    
    # Validate user access to the playlist and playlist existence
    playlist = get_playlist_db(user_id=user_id, user_role=user_role, playlist_id=playlist_id)
    if not playlist:
        logger.error(f"Playlist with ID {playlist_id} not found.")
        return False

    logger.info(
        f"Adding song {song_id} to playlist {playlist_id} at position {position}"
    )
    row = _upsert_one(
        """
        INSERT INTO playlist_songs (playlist_id, song_id, added_at, position)
        VALUES (%(playlist_id)s, %(song_id)s, NOW(), %(position)s)
        ON CONFLICT (playlist_id, song_id) DO UPDATE SET
            added_at = NOW(),
            position = EXCLUDED.position
        RETURNING *
        """,
        {
            "playlist_id": playlist_id,
            "song_id": song_id,
            "position": position,
        },
    )
    return bool(row)


def get_song_audio_file(user_role: str, song_id: UUID) -> Optional[bytes]:
    """
    -------------------------------------------------------
    Fetches the audio file for a given song from the database.
    -------------------------------------------------------
    Parameters:
       user_role - The role of the user requesting the audio file (str)
       song_id - The ID of the song (UUID)
    Returns:
      audio_file - The audio file for the song (bytes, optional)
    -------------------------------------------------------
    """
    try:
        s3_client = get_s3_client()
        song_id = _normalize_uuid(song_id)
        song = get_song(song_id=song_id)
        if not song or ( user_role != "admin" and song.meta.get("license") != "royalty-free" ):
            logger.error(f"Song with ID {song_id} not found in the database.")
            return None
        key = song.meta["object_file"]
        if not key:
            logger.error(f"Audio file for song {song_id} not found in S3 bucket.")
            return None
        response = s3_client.get_object(Bucket=S3_BUCKET_NAME, Key=key)
        audio_file = response["Body"].read() if response else None
        return audio_file
    except ClientError as e:
        if e.response["Error"]["Code"] == "NoSuchKey":
            logger.error(f"Audio file for song {song_id} not found in S3 bucket.")
            return None
        else:
            logger.error(f"Error fetching audio file for song {song_id}: {e}")
            raise e
    except Exception as e:
        logger.error(f"Error fetching audio file for song {song_id}: {e}")
        raise e


def get_all_songs_index() -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all songs from the database.
    -------------------------------------------------------
    Returns:
       songs - The fetched songs (list[Song])
    -------------------------------------------------------
    """
    logger.info("Fetching all songs from the database.")
    rows = _fetch_all("""
                      SELECT song_id, title, artist_ids, array_agg(artists.name) AS artist_names 
                      FROM songs
                      JOIN artists ON artists.person_id = ANY(songs.artist_ids)
                      GROUP BY song_id, title, artist_ids""")
    logger.info(f"Fetched {len(rows)} songs from the database.")
    return rows if rows else []


def get_all_artists_index() -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all artists from the database.
    -------------------------------------------------------
    Returns:
       artists - The fetched artists (list[Artist])
    -------------------------------------------------------
    """
    rows = _fetch_all("SELECT person_id, username, name FROM artists")
    return rows if rows else []

def get_all_playlists_index(user_id: UUID, user_role: str) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all playlists from the database.
    -------------------------------------------------------
    Parameters:
        user_id - The ID of the user requesting the playlists (UUID)
        user_role - The role of the user requesting the playlists (str)
    Returns:
       playlists - The fetched playlists (list[Playlist])
    -------------------------------------------------------
    """
    if user_role != "admin":
        rows = _fetch_all(
            """
            SELECT playlist_id, name, description 
            FROM playlists 
            WHERE public = TRUE OR %(user_id)s = ANY(user_ids)
            """,
            {"user_id": user_id},
        )
    else:
        rows = _fetch_all("SELECT playlist_id, name, description FROM playlists")
    return rows if rows else []


def add_song_to_playlist(
    playlist_id: UUID, song_id: UUID, position: Optional[str] = None
) -> bool:
    """
    -------------------------------------------------------
    Adds a song to a playlist in the database.
    -------------------------------------------------------
    Parameters:
       playlist_id - The ID of the playlist (UUID)
       song_id - The ID of the song to add (UUID)
       position - The position to add the song at (str, optional)
    Returns:
       success - True if the song was added successfully, False otherwise (bool)
    -------------------------------------------------------
    """
    song_id = _normalize_uuid(song_id)
    playlist_id = _normalize_uuid(playlist_id)

    if position is None:
        existing_positions = _get_playlist_song_positions(playlist_id)
        last_position = None
        if existing_positions:
            last_position = existing_positions[-1]["position"]
        position = next_position(last_position)

    logger.info(
        f"Adding song {song_id} to playlist {playlist_id} at position {position}"
    )
    row = _upsert_one(
        """
        INSERT INTO playlist_songs (playlist_id, song_id, added_at, position)
        VALUES (%(playlist_id)s, %(song_id)s, NOW(), %(position)s)
        ON CONFLICT (playlist_id, song_id) DO UPDATE SET
            added_at = NOW(),
            position = EXCLUDED.position
        RETURNING *
        """,
        {
            "playlist_id": playlist_id,
            "song_id": song_id,
            "position": position,
        },
    )
    return bool(row)


def remove_song_from_playlist(playlist_id: UUID, song_id: UUID) -> bool:
    """
    -------------------------------------------------------
    Removes a song from a playlist in the database.
    -------------------------------------------------------
    Parameters:
         playlist_id - The ID of the playlist (UUID)
         song_id - The ID of the song to remove (UUID)
    Returns:
       deleted_rows - True if the song was removed successfully, False otherwise (bool)
    -------------------------------------------------------
    """
    song_id = _normalize_uuid(song_id)
    playlist_id = _normalize_uuid(playlist_id)

    logger.info(f"Removing song {song_id} from playlist {playlist_id}")
    conn = get_postgres_conn(POST_DB)
    result = False
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM playlist_songs
                WHERE playlist_id = %(playlist_id)s AND song_id = %(song_id)s
                """,
                {"playlist_id": playlist_id, "song_id": song_id},
            )
            result = cursor.rowcount > 0
        conn.commit()
    except Exception as e:
        conn.rollback()
        logger.error(f"Error removing song {song_id} from playlist {playlist_id}: {e}")
        result = False
    finally:
        conn.close()
    return result


def reorder_song_in_playlist(
    user_id: UUID,
    user_role: str,
    playlist_id: UUID,
    song_id: UUID,
    before_song_id: Optional[UUID] = None,
    after_song_id: Optional[UUID] = None,
    recursive: bool = False
) -> str:
    """
    -------------------------------------------------------
    Moves a song to a new position in a playlist, before
    `before_song_id` and after `after_song_id`. Pass one of them
    to move to the start or end of the playlist.
    -------------------------------------------------------
    Parameters:
        playlist_id - The ID of the playlist (UUID)
        song_id - The ID of the song to move (UUID)
        before_song_id - The ID of the song that should come after the moved song (UUID, optional)
        after_song_id - The ID of the song that should come before the moved song (UUID, optional)
        recursive - Whether this is a recursive call to handle rebalancing (bool, optional)
    Returns:
        position - The new position of the moved song (str)
    -------------------------------------------------------
    """
    assert (
        before_song_id or after_song_id
    ), "Either before_song_id or after_song_id must be provided"
    
    playlist = get_playlist(playlist_id=playlist_id)
    if not playlist:
        logger.error(f"Playlist with ID {playlist_id} not found.")
        return False
    elif user_role != "admin" and user_id not in playlist.user_ids:
        logger.error(
            f"User {user_id} does not have permission to reorder songs in playlist {playlist_id}."
        )
        raise AccessDeniedError(
            f"User {user_id} does not have permission to reorder songs in playlist {playlist_id}."
        )

    playlist_id = _normalize_uuid(playlist_id)
    song_id = _normalize_uuid(song_id)
    before_song_id = _normalize_uuid(before_song_id) if before_song_id else None
    after_song_id = _normalize_uuid(after_song_id) if after_song_id else None
    existing_positions = {
        row["song_id"]: row["position"]
        for row in _get_playlist_song_positions(playlist_id)
    }

    assert (
        song_id in existing_positions
    ), f"Song {song_id} is not in playlist {playlist_id}"

    before_position = existing_positions.get(before_song_id) if before_song_id else None
    after_position = existing_positions.get(after_song_id) if after_song_id else None

    if before_position is None and before_song_id is not None:
        logger.warning(
            f"Before song {before_song_id} is not in playlist {playlist_id}. Ignoring."
        )
        return None
    elif after_position is None and after_song_id is not None:
        logger.warning(
            f"After song {after_song_id} is not in playlist {playlist_id}. Ignoring."
        )
        return None
    try:
        new_position = position_between(before_position, after_position)
    except InsertionError as e:
        logger.info(
            f"Rebalancing positions in playlist {playlist_id} due to insertion error: {e}"
        )
        # Rebalance positions
        playlist_rebalance(playlist_id)
        # Retry the operation recursively
        if not recursive:
            return reorder_song_in_playlist(
                user_id, user_role,
                playlist_id, song_id, before_song_id, after_song_id, recursive=True
            )
        else:
            logger.error("Failed to reorder song after rebalancing.")
            return None
        
    row = _upsert_one(
        """
        UPDATE playlist_songs SET position = %(position)s
        WHERE playlist_id = %(playlist_id)s AND song_id = %(song_id)s
        RETURNING *
        """,
        {"position": new_position, "playlist_id": playlist_id, "song_id": song_id},
    )
    return new_position if row else None
    

def _get_playlist_song_positions(playlist_id: UUID) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches the positions of all songs in a given playlist from the database.
    -------------------------------------------------------
    Parameters:
        playlist_id - The ID of the playlist (UUID)
    Returns:
        positions - song id, position mapping for the songs in the playlist (list[dict[str, Any]])
    -------------------------------------------------------
    """
    playlist_id = _normalize_uuid(playlist_id)
    query = """
        SELECT song_id, position FROM playlist_songs
        WHERE playlist_id = %(playlist_id)s
        ORDER BY position
    """
    return _fetch_all(query, {"playlist_id": playlist_id})


@lru_cache(maxsize=1024)
def get_songs_in_playlist(user_id, user_role, playlist_id: UUID, playlist_name: str = None) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all songs in a given playlist from the database,
    ordered by their position.
    -------------------------------------------------------
    Parameters:
        user_id - The ID of the user making the request (UUID)
        user_role - The role of the user making the request (str)
        playlist_id - The ID of the playlist (UUID)
        playlist_name - The name of the playlist (str, optional)
    Returns:
        songs - The songs in the playlist, ordered by position (list[Song])
    -------------------------------------------------------
    """
    assert playlist_id or playlist_name, "Either playlist_id or playlist_name must be provided"
    if (playlist_id is None) == (playlist_name is None):
        raise ValueError("Provide either playlist_id or playlist_name, not both.")

    playlist = get_playlist(name=playlist_name) if playlist_name else get_playlist(playlist_id=playlist_id)
    if not playlist:
        logger.warning(f"Playlist not found with ID: {playlist_id} or name: {playlist_name}")
        return []
    playlist_id = _normalize_uuid(playlist.playlist_id)
    if user_role != "admin" and user_id not in playlist.user_ids and not playlist.public:
        logger.warning(f"User {user_id} does not have access to playlist {playlist_id}.")
        raise AccessDeniedError(f"User {user_id} does not have access to playlist {playlist_id}.")
    
    if playlist.is_album:
        album_id = playlist.playlist_id
        query = "SELECT * FROM songs WHERE meta->>'album' = %(album_id)s "
        params = {"album_id": str(album_id)}
    else:
        query = """
            SELECT s.*, ps.position
            FROM playlist_songs ps
            JOIN songs s ON ps.song_id = s.song_id
            WHERE ps.playlist_id = %(playlist_id)s
            ORDER BY ps.position ASC
        """
        params = {"playlist_id": playlist_id}
        
    logger.debug(f"Fetching songs in playlist with query: {query} and params: {params}")
    rows = _fetch_all(query, params)
    return [Song(**row) for row in rows] if rows else []


def insert_album(album: Playlist) -> Optional[Playlist]:
    """
    -------------------------------------------------------
    Inserts or updates an album in the database.
    -------------------------------------------------------
    Parameters:
       album - The album to insert or update (Playlist)
    Returns:
       album - The inserted or updated album (Playlist)
    -------------------------------------------------------
    """
    return _upsert_playlist(album, is_album=True)


def create_playlist(playlist: Playlist) -> Optional[Playlist]:
    """
    -------------------------------------------------------
    Inserts or updates a playlist in the database.
    -------------------------------------------------------
    Parameters:
        playlist - The playlist to insert or update (Playlist)
    Returns:
        playlist - The inserted or updated playlist (Playlist)
    -------------------------------------------------------
    """
    return _upsert_playlist(playlist, is_album=False)


def delete_playlist(playlist_id: UUID) -> bool:
    """
    -------------------------------------------------------
    Deletes a playlist and its associated songs from the database.
    -------------------------------------------------------
    Parameters:
       playlist_id - The ID of the playlist to delete (UUID)
    Returns:
         success - True if the playlist was deleted successfully, False otherwise (bool)
    -------------------------------------------------------
    """
    playlist_id = _normalize_uuid(playlist_id)
    logger.info(f"Deleting playlist {playlist_id} and its associated songs.")
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM playlist_songs
                WHERE playlist_id = %(playlist_id)s
                """,
                {"playlist_id": playlist_id},
            )
            conn.execute(
                """
                DELETE FROM playlists
                WHERE playlist_id = %(playlist_id)s
                """,
                {"playlist_id": playlist_id},
            )
        conn.commit()
        
    except Exception as e:
        logger.error(f"Error deleting playlist {playlist_id}: {e}")
        conn.rollback()
    finally:
        conn.close()
    return True
            


def playlist_rebalance(playlist_id: UUID) -> bool:
    """
    -------------------------------------------------------
    rebalances the positions of songs in a given playlist to ensure
    that there is enough space between positions for future insertions.
    -------------------------------------------------------
    Parameters:
        playlist_id - The ID of the playlist to rebalance (UUID)
    Returns:
        success - True if the rebalance was successful, False otherwise (bool)
    -------------------------------------------------------
    """
    existing_positions = {
            row["song_id"]: row["position"]
            for row in _get_playlist_song_positions(playlist_id)
        }
    new_positions, last_position = {}, None
    for index, (song_id, _) in enumerate(existing_positions.items()):
        last_position = next_position(None) if index == 0 else next_position(last_position)
        new_positions[song_id] = last_position
    
    # Update the positions in the database
    conn = get_postgres_conn(POST_DB)
    result = False
    try:
        with conn.cursor() as cursor:
            for song_id, position in new_positions.items():
                cursor.execute(
                    """
                    UPDATE playlist_songs SET position = %(position)s
                    WHERE playlist_id = %(playlist_id)s AND song_id = %(song_id)s
                    """,
                    {"position": position, "playlist_id": playlist_id, "song_id": song_id},
                )
        conn.commit()
        logger.info(f"Rebalanced positions for playlist {playlist_id}.")
        result = True
    except Exception as e:
        conn.rollback()
        logger.error(f"Error rebalancing positions for playlist {playlist_id}: {e}")
    finally:
        conn.close()
    return result
