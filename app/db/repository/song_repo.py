"""
-------------------------------------------------------
Song Repository
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""
# Imports
from typing import Any, Optional
from uuid import UUID
from psycopg2.extras import Json, register_uuid
from app.db.conn import get_postgres_conn
from app.db.repository.base_db import (
    get_db_name,
    normalize_uuid_list,
    normalize_uuid,
    normalize_text,
    fetch_one,
    fetch_all,
    ttl_cache,
    upsert_one,
)
from app.db.schema import Song
from app.utils.logger import get_logger


# Constants
logger = get_logger(__name__, "info")
register_uuid()
SONG_CACHE_TTL_SECONDS = 30.0


def _clear_song_caches() -> None:
    """
    -------------------------------------------------------
    Clear get_song cache and dependent artist/playlist song caches.
    -------------------------------------------------------
    """
    get_song.cache_clear()
    from app.db.repository import artist_repo, playlist_repo

    artist_repo.get_songs_by_artist.cache_clear()
    playlist_repo.get_songs_in_playlist.cache_clear()


def _meta_to_dict(meta: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Converts a SongMetadata model or dict into a plain dict.
    -------------------------------------------------------
    Parameters:
       meta - metadata model or dictionary (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    if meta is None:
        return {}
    if isinstance(meta, dict):
        return dict(meta)
    if hasattr(meta, "model_dump"):
        return meta.model_dump()
    return dict(meta)


def _has_valid_embedding(audio_embedding: Optional[list[float]]) -> bool:
    """
    -------------------------------------------------------
    Returns True when audio_embedding is non-empty and not all zeros.
    -------------------------------------------------------
    Parameters:
       audio_embedding - audio embedding vector (Optional[list[float]])
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    return (
        audio_embedding is not None
        and len(audio_embedding) > 0
        and not all(v == 0 for v in audio_embedding)
    )


@ttl_cache(maxsize=1024, ttl=SONG_CACHE_TTL_SECONDS)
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
        song_id = normalize_uuid(song_id)
        query = "SELECT * FROM songs WHERE song_id = %(song_id)s"
        params = {"song_id": song_id}
    else:
        title = normalize_text(title)
        query = "SELECT * FROM songs WHERE title = %(title)s"
        params = {"title": title}
    logger.debug(f"Fetching song with query: {query} and params: {params}")
    row = fetch_one(query, params)
    return Song(**row) if row else None


def insert_song(
    song: Song, audio_embedding: Optional[list[float]] = None
) -> Optional[Song]:
    """
    -------------------------------------------------------
    Inserts or updates a song in the database.
    -------------------------------------------------------
    Parameters:
       song - The song to insert or update (Song)
       audio_embedding - Optional audio embedding for the song (list of float)
    Returns:
       song - The inserted or updated song (Song)
    -------------------------------------------------------
    """

    song_id = normalize_uuid(song.song_id)
    title = normalize_text(song.title)
    artist_ids = normalize_uuid_list(song.artist_ids)
    meta_dict = _meta_to_dict(song.meta)
    metadata = Json(meta_dict) if song.meta is not None else None

    logger.info(
        f"Inserting/updating song : {title}, m {meta_dict.get('album') or 'No Album'}"
    )
    row = upsert_one(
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
    _clear_song_caches()

    if _has_valid_embedding(audio_embedding):
        logger.info(f"Storing audio embedding for song : {title}, {song_id}")
        upsert_song_embedding(song_id, audio_embedding)  # type: ignore[arg-type]

    return Song(**row) if row else None


def get_song_embedding(
    song_id: UUID | str, model: str = "mert"
) -> Optional[list[float]]:
    """
    -------------------------------------------------------
    Fetches the embedding vector for a song and model.
    -------------------------------------------------------
    Parameters:
       song_id - The ID of the song (UUID | str)
       model - Embedding model identifier (str, default 'mert')
    Returns:
       vector - The embedding vector if present, else None
    -------------------------------------------------------
    """
    normalized_id = normalize_uuid(song_id)
    row = fetch_one(
        """
        SELECT vector
        FROM embeddings
        WHERE song_id = %(song_id)s AND model = %(model)s
        """,
        {"song_id": normalized_id, "model": normalize_text(model) or "mert"},
    )
    vector = row.get("vector") if row else None
    return list(vector) if vector is not None else None


def upsert_song_embedding(
    song_id: UUID | str, audio_embedding: list[float], model: str = "mert"
) -> bool:
    """
    -------------------------------------------------------
    Inserts or updates an embedding vector for a song.
    -------------------------------------------------------
    Parameters:
       song_id - The ID of the song (UUID | str)
       audio_embedding - Embedding vector floats (list[float])
       model - Embedding model identifier (str, default 'mert')
    Returns:
       updated - True when upserted, False if vector was empty or all zeros
    -------------------------------------------------------
    """
    if not _has_valid_embedding(audio_embedding):
        return False

    normalized_id = normalize_uuid(song_id)
    row = upsert_one(
        """
        INSERT INTO embeddings (song_id, model, vector)
        VALUES (%(song_id)s, %(model)s, %(vector)s)
        ON CONFLICT (song_id, model) DO UPDATE SET
            vector = EXCLUDED.vector
        RETURNING song_id
        """,
        {
            "song_id": normalized_id,
            "model": normalize_text(model) or "mert",
            "vector": [float(v) for v in audio_embedding],
        },
    )
    return bool(row)


def update_song(
    song_id: UUID | str,
    *,
    title: Optional[str] = None,
    artist_ids: Optional[list[UUID]] = None,
    meta_updates: Optional[dict] = None,
) -> Optional[Song]:
    """
    -------------------------------------------------------
    Updates title, artist_ids, and/or merges JSONB meta fields for a song.
    -------------------------------------------------------
    Parameters:
       song_id - The ID of the song to update (UUID | str)
       title - Optional replacement title (str)
       artist_ids - Optional replacement artist UUID list (list[UUID])
       meta_updates - Optional dict of metadata keys to merge into songs.meta
    Returns:
       song - The updated Song, or None if the song does not exist
    -------------------------------------------------------
    """
    normalized_id = normalize_uuid(song_id)
    existing = get_song(song_id=normalized_id)
    if not existing:
        return None

    new_title = normalize_text(title) if title is not None else existing.title
    new_artist_ids = (
        normalize_uuid_list(artist_ids)
        if artist_ids is not None
        else normalize_uuid_list(existing.artist_ids)
    )
    merged_meta = _meta_to_dict(existing.meta)
    if meta_updates:
        merged_meta.update(meta_updates)

    row = upsert_one(
        """
        UPDATE songs
        SET title = %(title)s,
            artist_ids = %(artist_ids)s,
            meta = %(metadata)s,
            updated_at = NOW()
        WHERE song_id = %(song_id)s
        RETURNING *
        """,
        {
            "song_id": normalized_id,
            "title": new_title,
            "artist_ids": new_artist_ids,
            "metadata": Json(merged_meta),
        },
    )
    _clear_song_caches()
    return Song(**row) if row else None


def delete_song(song_id: UUID | str) -> Optional[Song]:
    """
    -------------------------------------------------------
    Deletes a song and all dependent rows in a single transaction.
    -------------------------------------------------------
    Parameters:
       song_id - The ID of the song to delete (UUID | str)
    Returns:
       song - The deleted Song snapshot, or None if not found
    -------------------------------------------------------
    """
    normalized_id = normalize_uuid(song_id)
    existing = get_song(song_id=normalized_id)
    if not existing:
        return None

    conn = get_postgres_conn(get_db_name())
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "DELETE FROM playlist_songs WHERE song_id = %(song_id)s",
                {"song_id": normalized_id},
            )
            cursor.execute(
                "DELETE FROM user_likes WHERE target_id = %(song_id)s AND target_type = 'SONG'",
                {"song_id": normalized_id},
            )
            cursor.execute(
                "DELETE FROM user_listens WHERE target_id = %(song_id)s AND target_type = 'SONG'",
                {"song_id": normalized_id},
            )
            cursor.execute(
                "DELETE FROM embeddings WHERE song_id = %(song_id)s",
                {"song_id": normalized_id},
            )
            cursor.execute(
                "DELETE FROM songs WHERE song_id = %(song_id)s",
                {"song_id": normalized_id},
            )
        conn.commit()
    except Exception as e:
        logger.error(f"Error deleting song {normalized_id}: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

    _clear_song_caches()
    return existing


def get_all_songs_index() -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all songs from the database with artist names and index metadata.
    -------------------------------------------------------
    Returns:
       songs - The fetched song index rows (list[dict[str, Any]])
    -------------------------------------------------------
    """
    logger.info("Fetching all songs from the database.")
    rows = fetch_all(
        """
        SELECT
            songs.song_id,
            songs.title,
            songs.artist_ids,
            COALESCE(array_agg(artists.name) FILTER (WHERE artists.name IS NOT NULL), '{}') AS artist_names,
            songs.meta->>'cover_art' AS cover_art,
            COALESCE(NULLIF(songs.meta->>'duration', '')::numeric::int, 0) AS duration,
            COALESCE(songs.meta->'genres', '[]'::jsonb) AS genres,
            songs.meta->>'generated_for_user_id' AS generated_for_user_id,
            COALESCE(BOOL_OR(artists.username = 'sniffle-ai'), FALSE) AS ai_generated
        FROM songs
        LEFT JOIN artists ON artists.person_id = ANY(songs.artist_ids)
        GROUP BY songs.song_id, songs.title, songs.artist_ids, songs.meta
        """
    )
    logger.info(f"Fetched {len(rows)} songs from the database.")
    return rows if rows else []


def get_generated_songs_for_user(user_id: str) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches AI-generated songs created for a given user ordered newest first.
    -------------------------------------------------------
    Parameters:
       user_id - The requesting user's Clerk/external user ID (str)
    Returns:
       songs - Matching song rows (list[dict[str, Any]])
    -------------------------------------------------------
    """
    rows = fetch_all(
        """
        SELECT
            songs.song_id,
            songs.title,
            songs.artist_ids,
            COALESCE(array_agg(artists.name) FILTER (WHERE artists.name IS NOT NULL), '{}') AS artist_names,
            songs.meta,
            songs.created_at,
            songs.updated_at
        FROM songs
        LEFT JOIN artists ON artists.person_id = ANY(songs.artist_ids)
        WHERE songs.meta->>'generated_for_user_id' = %(user_id)s
        GROUP BY songs.song_id, songs.title, songs.artist_ids, songs.meta, songs.created_at, songs.updated_at
        ORDER BY songs.created_at DESC
        """,
        {"user_id": normalize_text(user_id)},
    )
    return rows if rows else []


def get_all_songs_with_health() -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all songs joined with artist names and MERT embeddings
    for admin health inspection and missing-task scans.
    -------------------------------------------------------
    Returns:
       songs - Songs with metadata and embedding vector (list[dict[str, Any]])
    -------------------------------------------------------
    """
    rows = fetch_all(
        """
        SELECT
            songs.song_id,
            songs.title,
            songs.artist_ids,
            COALESCE(array_agg(artists.name) FILTER (WHERE artists.name IS NOT NULL), '{}') AS artist_names,
            songs.meta,
            songs.created_at,
            songs.updated_at,
            embeddings.vector AS embedding_vector
        FROM songs
        LEFT JOIN artists ON artists.person_id = ANY(songs.artist_ids)
        LEFT JOIN embeddings ON embeddings.song_id = songs.song_id AND embeddings.model = 'mert'
        GROUP BY songs.song_id, songs.title, songs.artist_ids, songs.meta, songs.created_at, songs.updated_at, embeddings.vector
        ORDER BY songs.created_at DESC
        """
    )
    return rows if rows else []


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
    rows = fetch_all(query)
    return rows if rows else []

