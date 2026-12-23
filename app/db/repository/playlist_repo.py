"""
-------------------------------------------------------
Playlist Repository
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
from typing import Optional, Any
from uuid import UUID
from psycopg2.extras import register_uuid
from app.db.repository.base_db import (
    normalize_uuid_list,
    normalize_uuid,
    normalize_text,
    fetch_one,
    fetch_all,
    get_db_name,
    ttl_cache,
    upsert_one,
    AccessDeniedError,
)
from app.db.schema import Playlist, PlaylistSong, Song, UserListens, LikeType
from app.db.conn import get_postgres_conn
from app.utils.logger import get_logger
from app.utils.song_ordering import next_position, position_between, InsertionError

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
register_uuid()
PLAYLIST_CACHE_TTL_SECONDS = 30.0

_PLAYLIST_COVER_ART_SQL = """
    COALESCE(
        NULLIF(p.cover_art, ''),
        CASE
            WHEN p.is_album THEN (
                SELECT CASE
                    WHEN LEFT(s.meta->>'cover_art', 5) = 's3://'
                        THEN '/api/songs/' || s.song_id::text || '/cover'
                    ELSE NULLIF(s.meta->>'cover_art', '')
                END
                FROM songs s
                WHERE s.meta->>'album' = p.playlist_id::text
                  AND NULLIF(s.meta->>'cover_art', '') IS NOT NULL
                ORDER BY s.created_at ASC
                LIMIT 1
            )
            ELSE (
                SELECT CASE
                    WHEN LEFT(s.meta->>'cover_art', 5) = 's3://'
                        THEN '/api/songs/' || s.song_id::text || '/cover'
                    ELSE NULLIF(s.meta->>'cover_art', '')
                END
                FROM playlist_songs ps
                JOIN songs s ON ps.song_id = s.song_id
                WHERE ps.playlist_id = p.playlist_id
                  AND NULLIF(s.meta->>'cover_art', '') IS NOT NULL
                ORDER BY ps.position ASC
                LIMIT 1
            )
        END
    ) AS cover_art
"""


@ttl_cache(maxsize=512, ttl=PLAYLIST_CACHE_TTL_SECONDS)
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
        playlist_id = normalize_uuid(playlist_id)
        query = "SELECT * FROM playlists WHERE playlist_id = %(playlist_id)s LIMIT 1"
        params = {"playlist_id": playlist_id}
    else:
        name = normalize_text(name)
        query = "SELECT * FROM playlists WHERE name = %(name)s LIMIT 1"
        params = {"name": name}
    logger.debug(f"Fetching playlist with query: {query} and params: {params}")
    row = fetch_one(query, params)
    return Playlist(**row) if row else None


def get_playlist_db(
    user_id,
    user_role,
    playlist_id: UUID | None = None,
    playlist_name: str | None = None,
) -> Optional[Playlist]:
    """
    -------------------------------------------------------
    Fetches a playlist from the database by ID.
    -------------------------------------------------------
    Parameters:
       user_id - The ID of the user making the request (str)
       user_role - The role of the user making the request (str)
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
        playlist_id = normalize_uuid(playlist_id)
        query = f"""
            SELECT p.playlist_id, p.name, p.description, p.user_ids, p.is_album,
                   p.created_at, p.updated_at, p.public,
                   {_PLAYLIST_COVER_ART_SQL}
            FROM playlists p
            WHERE p.playlist_id = %(playlist_id)s
        """
        params = {"playlist_id": playlist_id}
    else:
        playlist_name = normalize_text(playlist_name)
        query = f"""
            SELECT p.playlist_id, p.name, p.description, p.user_ids, p.is_album,
                   p.created_at, p.updated_at, p.public,
                   {_PLAYLIST_COVER_ART_SQL}
            FROM playlists p
            WHERE p.name = %(playlist_name)s
        """
        params = {"playlist_name": playlist_name}
    logger.debug(f"Fetching playlist with query: {query} and params: {params}")
    row = fetch_one(query, params)
    if row:
        playlist = Playlist(**row)
        if user_role != "admin" and (
            user_id not in playlist.user_ids or not playlist.public
        ) and not playlist.is_album:
            logger.warning(
                f"Access denied for user {user_id} to playlist {playlist.playlist_id}"
            )
            raise AccessDeniedError(
                f"User {user_id} does not have access to playlist {playlist.playlist_id}"
            )
        return playlist
    return None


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

    album_id = normalize_uuid(playlist.playlist_id)
    name = normalize_text(playlist.name)
    description = (
        normalize_text(playlist.description) if playlist.description else None
    )
    user_ids = [str(uid) for uid in (playlist.user_ids or [])]
    public = True

    logger.info(f"Inserting/updating {'album' if is_album else 'playlist'} : {name}")
    row = upsert_one(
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
    get_songs_in_playlist.cache_clear()
    return Playlist(**row) if row else None


def get_all_playlists_index(user_id: str, user_role: str) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all playlists from the database.
    -------------------------------------------------------
    Parameters:
        user_id - The ID of the user requesting the playlists (str)
        user_role - The role of the user requesting the playlists (str)
    Returns:
       playlists - The fetched playlists (list[Playlist])
    -------------------------------------------------------
    """
    if user_role != "admin":
        rows = fetch_all(
            f"""
            SELECT p.playlist_id, p.name, p.user_ids, p.is_album,
                   {_PLAYLIST_COVER_ART_SQL}
            FROM playlists p
            WHERE p.public = TRUE OR %(user_id)s = ANY(p.user_ids)
            """,
            {"user_id": user_id},
        )
    else:
        rows = fetch_all(
            f"""
            SELECT p.playlist_id, p.name, p.user_ids, p.is_album,
                   {_PLAYLIST_COVER_ART_SQL}
            FROM playlists p
            """
        )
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
    song_id = normalize_uuid(song_id)
    playlist_id = normalize_uuid(playlist_id)

    if position is None:
        existing_positions = _get_playlist_song_positions(playlist_id)
        last_position = None
        if existing_positions:
            last_position = existing_positions[-1]["position"]
        position = next_position(last_position)

    logger.info(
        f"Adding song {song_id} to playlist {playlist_id} at position {position}"
    )
    row = upsert_one(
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
    if row:
        get_songs_in_playlist.cache_clear()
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
    song_id = normalize_uuid(song_id)
    playlist_id = normalize_uuid(playlist_id)

    logger.info(f"Removing song {song_id} from playlist {playlist_id}")
    conn = get_postgres_conn(get_db_name())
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
    if result:
        get_songs_in_playlist.cache_clear()
    return result


def reorder_song_in_playlist(
    user_id: str,
    user_role: str,
    playlist_id: UUID,
    song_id: UUID,
    before_song_id: Optional[UUID] = None,
    after_song_id: Optional[UUID] = None,
    recursive: bool = False,
) -> str:
    """
    -------------------------------------------------------
    Moves a song to a new position in a playlist, before
    `before_song_id` and after `after_song_id`. Pass one of them
    to move to the start or end of the playlist.
    -------------------------------------------------------
    Parameters:
        user_id - The ID of the user making the request (str)
        user_role - The role of the user making the request (str)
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

    playlist_id = normalize_uuid(playlist_id)
    song_id = normalize_uuid(song_id)
    before_song_id = normalize_uuid(before_song_id) if before_song_id else None
    after_song_id = normalize_uuid(after_song_id) if after_song_id else None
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
                user_id,
                user_role,
                playlist_id,
                song_id,
                before_song_id,
                after_song_id,
                recursive=True,
            )
        else:
            logger.error("Failed to reorder song after rebalancing.")
            return None

    row = upsert_one(
        """
        UPDATE playlist_songs SET position = %(position)s
        WHERE playlist_id = %(playlist_id)s AND song_id = %(song_id)s
        RETURNING *
        """,
        {"position": new_position, "playlist_id": playlist_id, "song_id": song_id},
    )
    if row:
        get_songs_in_playlist.cache_clear()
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
    playlist_id = normalize_uuid(playlist_id)
    query = """
        SELECT song_id, position FROM playlist_songs
        WHERE playlist_id = %(playlist_id)s
        ORDER BY position
    """
    return fetch_all(query, {"playlist_id": playlist_id})


@ttl_cache(maxsize=1024, ttl=PLAYLIST_CACHE_TTL_SECONDS)
def get_songs_in_playlist(
    user_id: str, user_role: str, playlist_id: UUID, playlist_name: str = None
) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all songs in a given playlist from the database,
    ordered by their position.
    -------------------------------------------------------
    Parameters:
        user_id - The ID of the user making the request (str)
        user_role - The role of the user making the request (str)
        playlist_id - The ID of the playlist (UUID)
        playlist_name - The name of the playlist (str, optional)
    Returns:
        songs - The songs in the playlist, ordered by position (list[Song])
    -------------------------------------------------------
    """
    assert (
        playlist_id or playlist_name
    ), "Either playlist_id or playlist_name must be provided"
    if (playlist_id is None) == (playlist_name is None):
        raise ValueError("Provide either playlist_id or playlist_name, not both.")

    playlist = (
        get_playlist(name=playlist_name)
        if playlist_name
        else get_playlist(playlist_id=playlist_id)
    )
    if not playlist:
        logger.warning(
            f"Playlist not found with ID: {playlist_id} or name: {playlist_name}"
        )
        return []
    playlist_id = normalize_uuid(playlist.playlist_id)
    if (
        user_role != "admin"
        and user_id not in playlist.user_ids
        and not playlist.public
    ):
        logger.warning(
            f"User {user_id} does not have access to playlist {playlist_id}."
        )
        raise AccessDeniedError(
            f"User {user_id} does not have access to playlist {playlist_id}."
        )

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
    rows = fetch_all(query, params)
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
    playlist_id = normalize_uuid(playlist_id)
    logger.info(f"Deleting playlist {playlist_id} and its associated songs.")
    conn = get_postgres_conn(get_db_name())
    result = False
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                DELETE FROM playlist_songs
                WHERE playlist_id = %(playlist_id)s
                """,
                {"playlist_id": playlist_id},
            )
            cursor.execute(
                """
                DELETE FROM playlists
                WHERE playlist_id = %(playlist_id)s
                """,
                {"playlist_id": playlist_id},
            )
        conn.commit()
        result = True

    except Exception as e:
        logger.error(f"Error deleting playlist {playlist_id}: {e}")
        conn.rollback()
    finally:
        conn.close()
    if result:
        get_playlist.cache_clear()
        get_songs_in_playlist.cache_clear()
    return result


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
        last_position = (
            next_position(None) if index == 0 else next_position(last_position)
        )
        new_positions[song_id] = last_position

    # Update the positions in the database
    conn = get_postgres_conn(get_db_name())
    result = False
    try:
        with conn.cursor() as cursor:
            for song_id, position in new_positions.items():
                cursor.execute(
                    """
                    UPDATE playlist_songs SET position = %(position)s
                    WHERE playlist_id = %(playlist_id)s AND song_id = %(song_id)s
                    """,
                    {
                        "position": position,
                        "playlist_id": playlist_id,
                        "song_id": song_id,
                    },
                )
        conn.commit()
        logger.info(f"Rebalanced positions for playlist {playlist_id}.")
        result = True
    except Exception as e:
        conn.rollback()
        logger.error(f"Error rebalancing positions for playlist {playlist_id}: {e}")
    finally:
        conn.close()
    if result:
        get_songs_in_playlist.cache_clear()
    return result

def get_trending_playlists(limit: int = 10) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches trending playlists based on the number of songs they have.
    -------------------------------------------------------
    Parameters:
       limit - The maximum number of playlists to fetch (int)
    Returns:
       playlists - The fetched trending playlists (list[dict])
    -------------------------------------------------------
    """
    query = f"""
        WITH ranked_playlists AS (
            SELECT
                p.playlist_id,
                SUM(ul.listen_count) AS count
            FROM {Playlist.__tablename__} p
            INNER JOIN {UserListens.__tablename__} ul
                ON p.playlist_id = ul.target_id
                AND ul.target_type = %(target_type)s
            WHERE p.public = TRUE
            GROUP BY p.playlist_id
            ORDER BY count DESC
            LIMIT %(limit)s
        )
        SELECT
            p.playlist_id AS id,
            p.name,
            rp.count,
            {_PLAYLIST_COVER_ART_SQL}
        FROM ranked_playlists rp
        JOIN {Playlist.__tablename__} p
            ON p.playlist_id = rp.playlist_id
        ORDER BY rp.count DESC
    """
    params = {"limit": limit, "target_type": LikeType.PLAYLIST}
    rows = fetch_all(query, params)
    return rows if rows else []