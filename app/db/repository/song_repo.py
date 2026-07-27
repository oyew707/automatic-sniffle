"""
-------------------------------------------------------
Song Repository
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
from functools import lru_cache
import os
from typing import Any, Optional
from uuid import UUID
from psycopg2.extras import Json, register_uuid
from app.db.repository.base_db import (
    normalize_uuid_list,
    normalize_uuid,
    normalize_text,
    fetch_one,
    fetch_all,
    upsert_one,
)
from app.db.schema import LikeType, Song, UserListens
from app.utils.logger import get_logger


# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
register_uuid()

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

    song_id = normalize_uuid(song.song_id)
    title = normalize_text(song.title)
    artist_ids = normalize_uuid_list(song.artist_ids)
    metadata = Json(song.meta.model_dump()) if song.meta else None

    logger.info(
        f"Inserting/updating song : {title}, m {song.meta.album if metadata else 'No Album'}"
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
    get_song.cache_clear()  # Clear the cache for get_song to ensure fresh data is

    # Store the audio embedding in a separate table for embeddings
    logger.info(f"Storing audio embedding for song : {title}, {song_id}")
    upsert_one(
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
    rows = fetch_all("""
                      SELECT song_id, title, artist_ids, array_agg(artists.name) AS artist_names 
                      FROM songs
                      JOIN artists ON artists.person_id = ANY(songs.artist_ids)
                      GROUP BY song_id, title, artist_ids""")
    logger.info(f"Fetched {len(rows)} songs from the database.")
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

def get_trending_songs(limit: int = 10) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches trending songs based on the number of listens.
    -------------------------------------------------------
    Parameters:
       limit - The maximum number of songs to fetch (int)
    Returns:
       songs - The fetched trending songs (list[dict])
    -------------------------------------------------------
    """
    query = f"""
        SELECT 
            s.song_id AS id, 
            ANY_VALUE(s.title) AS name, 
            ANY_VALUE(s.meta) ->> 'cover_art' AS cover_art,
            SUM(ul.listen_count) AS count
        FROM {Song.__tablename__} s
        INNER JOIN {UserListens.__tablename__} ul 
            ON s.song_id = ul.target_id
            AND ul.target_type = %(target_type)s
        GROUP BY s.song_id
        ORDER BY count DESC
        LIMIT %(limit)s
    """
    params = {"limit": limit, "target_type": LikeType.SONG}
    rows = fetch_all(query, params)
    return rows if rows else []

