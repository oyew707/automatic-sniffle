"""
-------------------------------------------------------
Artist Repository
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
    normalize_uuid,
    normalize_text,
    fetch_one,
    fetch_all,
    ttl_cache,
    upsert_one,
)
from app.db.schema import Artist, Song, UserListens, LikeType
from app.utils.logger import get_logger

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
register_uuid()
AI_ARTIST_USERNAME = "sniffle-ai"
AI_ARTIST_NAME = "Sniffle AI"
ARTIST_CACHE_TTL_SECONDS = 30.0


@ttl_cache(maxsize=512, ttl=ARTIST_CACHE_TTL_SECONDS)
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
        username = normalize_text(username)
        query = "SELECT * FROM artists WHERE username = %(username)s"
        params = {"username": username}
    else:
        artist_id = normalize_uuid(artist_id)
        query = "SELECT * FROM artists WHERE person_id = %(artist_id)s"
        params = {"artist_id": artist_id}
    logger.debug(f"Fetching artist with query: {query} and params: {params}")
    row = fetch_one(query, params)
    return Artist(**row) if row else None


@ttl_cache(maxsize=1024, ttl=ARTIST_CACHE_TTL_SECONDS)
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
    artist_id = normalize_uuid(artist_id)
    query = "SELECT * FROM songs WHERE %(artist_id)s = ANY(artist_ids)"
    params = {"artist_id": artist_id}
    logger.debug(f"Fetching songs by artist with query: {query} and params: {params}")
    rows = fetch_all(query, params)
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
    artist_id = normalize_uuid(artist.person_id)
    username = normalize_text(artist.username)
    name = normalize_text(artist.name)
    is_band = bool(artist.is_band)

    logger.info(f"Inserting/updating artist : {name}")
    row = upsert_one(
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


def get_all_artists_index() -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all artists from the database.
    -------------------------------------------------------
    Returns:
       artists - The fetched artists (list[Artist])
    -------------------------------------------------------
    """
    rows = fetch_all("SELECT person_id, username, name FROM artists")
    return rows if rows else []


def get_or_create_ai_artist() -> Artist:
    """
    -------------------------------------------------------
    Fetches or creates the reserved Sniffle AI system artist.
    -------------------------------------------------------
    Returns:
       artist - The dedicated Sniffle AI Artist record (Artist)
    -------------------------------------------------------
    """
    existing = get_artist(username=AI_ARTIST_USERNAME)
    if existing:
        return existing

    ai_artist = Artist(
        username=AI_ARTIST_USERNAME,
        name=AI_ARTIST_NAME,
        is_band=False,
    )
    created = insert_artist(ai_artist)
    if created is None:
        raise RuntimeError("Failed to create Sniffle AI artist")
    return created


def get_trending_artists(limit: int = 10) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches trending artists based on the number of listens.
    -------------------------------------------------------
    Parameters:
       limit - The maximum number of artists to fetch (int)
    Returns:
       artists - The fetched trending artists (list[dict])
    -------------------------------------------------------
    """
    query = f"""
        -- Fetch trending artists based on the number of listens
        WITH song_artist_mapping AS (
            SELECT 
                UNNEST(s.artist_ids) AS artist_id,
                s.song_id
            FROM {Song.__tablename__} s
        ),
        song_listen_counts AS (
            SELECT 
                sam.artist_id,
                SUM(ul.listen_count) AS total_count
            FROM song_artist_mapping sam
            JOIN {UserListens.__tablename__} ul 
                ON sam.song_id = ul.target_id
            WHERE ul.target_type = %(target_type)s
            GROUP BY sam.artist_id
        )
        SELECT 
            a.person_id AS id,
            a.name,
            COALESCE(slc.total_count, 0) AS count,
            a.cover_art
        FROM {Artist.__tablename__} a
        LEFT JOIN song_listen_counts slc 
            ON a.person_id = slc.artist_id
        ORDER BY count DESC
        LIMIT %(limit)s
    """
    params = {"limit": limit, "target_type": LikeType.SONG}
    rows = fetch_all(query, params)
    return rows if rows else []
