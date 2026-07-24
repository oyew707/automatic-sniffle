"""
-------------------------------------------------------
User Repository
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
from typing import Optional
from uuid import UUID
from app.db.schema import LikeType, UserLike
from app.db.repository.base_db import fetch_all, run, ensure_table_exists
from app.utils.logger import get_logger

# Constants
logger = get_logger(__name__, "info")
ensure_table_exists(UserLike)

def toggle_user_like(
    user_id: UUID, target_id: UUID, target_type: LikeType, should_add: bool
) -> None:
    """
    -------------------------------------------------------
    Toggle the like status of a song or playlist for a user.
    -------------------------------------------------------
    Parameters:
        user_id - The ID of the user (UUID)
        target_id - The ID of the song or playlist to like/unlike (UUID)
        target_type - The type of the item to like/unlike (LikeType)
        should_add - True to like, False to unlike (bool)
    -------------------------------------------------------
    """
    if should_add:
        query = f"""
        INSERT INTO {UserLike.__tablename__}
        (user_id, target_id, target_type, created_at)
        VALUES (%(user_id)s, %(target_id)s, %(target_type)s, NOW()) 
        ON CONFLICT (user_id, target_id, target_type) DO NOTHING"""
    else:
        query = f"""
        DELETE FROM {UserLike.__tablename__}
        WHERE user_id = %(user_id)s 
            AND target_id = %(target_id)s 
            AND target_type = %(target_type)s
        """
    params = {
        "user_id": user_id,
        "target_id": target_id,
        "target_type": target_type,
    }
    result = run(query=query, params=params)
    return result


def get_user_liked_songs(user_id: UUID) -> Optional[list[UUID]]:
    """
    -------------------------------------------------------
    Get the list of liked songs for a user.
    -------------------------------------------------------
    Parameters:
         user_id - The ID of the user (UUID)
    Returns:
        A list of liked song IDs (list[UUID]) or None if the user has no liked songs.
    -------------------------------------------------------
    """
    query = f"""
    SELECT target_id 
    FROM {UserLike.__tablename__} 
    WHERE user_id = %(user_id)s 
        AND target_type = %(target_type)s
    """
    params = {"user_id": user_id, "target_type": LikeType.SONG}
    result = fetch_all(query=query, params=params)
    return [row["target_id"] for row in result] if result else []


def get_user_liked_playlists(user_id: UUID) -> Optional[list[UUID]]:
    """
    -------------------------------------------------------
    Get the list of liked playlists for a user.
    -------------------------------------------------------
    Parameters:
         user_id - The ID of the user (UUID)
    Returns:
        A list of liked playlist IDs (list[UUID]) or None if the user has no liked playlists.
    -------------------------------------------------------
    """
    query = f"""
    SELECT target_id 
    FROM {UserLike.__tablename__} 
    WHERE user_id = %(user_id)s 
        AND target_type = %(target_type)s
    """
    params = {"user_id": user_id, "target_type": LikeType.PLAYLIST}
    result = fetch_all(query=query, params=params)
    return [row["target_id"] for row in result] if result else []
