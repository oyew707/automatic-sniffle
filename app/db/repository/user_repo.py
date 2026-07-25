"""
-------------------------------------------------------
User Repository
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
import os
from typing import Optional
from uuid import UUID
import json
from functools import lru_cache
import random
from collections import OrderedDict
from app.db.schema import LikeType, User, UserLike, UserListens
from app.db.repository.base_db import (
    fetch_all,
    fetch_one,
    run,
    ensure_table_exists,
    upsert_one,
)
from app.utils.logger import get_logger

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
ensure_table_exists(User)
ensure_table_exists(UserLike)
ensure_table_exists(UserListens)
MAX_RECENT_LISTENS = 20  # Maximum number of recent listens to store for a user
RANDOM_IMAGE_URLS = [
    "https://randomimageurl.com/assets/images/local/20260103_0531_Humorous%20Scene_simple_compose_01ke20wfqtfzt9ykbxzsxxsqzf%20%281%29_compressed_q80.jpeg",
    "https://randomimageurl.com/assets/images/local/20260103_0546_Comical%20Canine%20Antics_simple_compose_01ke21r3vee45bpswvphtg01e5_compressed_q80.jpeg",
    "https://images.unsplash.com/photo-1779448069973-2b8f2d928cb0?ixid=M3w4MjcwNjd8MHwxfHJhbmRvbXx8fHx8fHx8fDE3ODQ5MTUzNDh8&ixlib=rb-4.1.0&fit=max&q=80&auto=format",
    "https://images.unsplash.com/photo-1782210887712-bb2501754070?ixid=M3w4MjcwNjd8MHwxfHJhbmRvbXx8fHx8fHx8fDE3ODQ5MTUzNDh8&ixlib=rb-4.1.0&fit=max&q=80&auto=format",
]


def toggle_user_like(
    user_id: str, target_id: UUID, target_type: LikeType, should_add: bool
) -> None:
    """
    -------------------------------------------------------
    Toggle the like status of a song or playlist for a user.
    -------------------------------------------------------
    Parameters:
        user_id - The ID of the user (str)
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
    logger.debug(
        f"{'Adding' if should_add else 'Removing'} like for user {user_id} on {target_type} {target_id}"
    )
    params = {
        "user_id": user_id,
        "target_id": target_id,
        "target_type": target_type,
    }
    result = run(query=query, params=params)

    # Invalidate cached like-lists for this user since the underlying data changed
    if target_type == LikeType.SONG:
        get_user_liked_songs.cache_clear()
    elif target_type == LikeType.PLAYLIST:
        get_user_liked_playlists.cache_clear()
    return result


@lru_cache(maxsize=512)
def get_user_liked_songs(user_id: str) -> Optional[list[UUID]]:
    """
    -------------------------------------------------------
    Get the list of liked songs for a user.
    -------------------------------------------------------
    Parameters:
         user_id - The ID of the user (str)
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


@lru_cache(maxsize=512)
def get_user_liked_playlists(user_id: str) -> Optional[list[UUID]]:
    """
    -------------------------------------------------------
    Get the list of liked playlists for a user.
    -------------------------------------------------------
    Parameters:
         user_id - The ID of the user (str)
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


def get_user(user_id: str) -> User:
    """
    -------------------------------------------------------
    Get user information.
    -------------------------------------------------------
    Parameters:
         user_id - The ID of the user (str)
    Returns:
        A User object containing the listened items (User)
    -------------------------------------------------------
    """
    query = f"""
    SELECT *
    FROM {User.__tablename__}
    WHERE user_id = %(user_id)s
    """
    params = {"user_id": user_id}
    result = fetch_one(query=query, params=params)
    return User(**result) if result else None


def track_user_listen(
    user_id: str,
    user_name: str,
    user_full_name: str,
    target_id: UUID,
    target_type: LikeType,
) -> None:
    """
    -------------------------------------------------------
    Track a user's listen to a song or playlist.
    -------------------------------------------------------
    Parameters:
        user_id - The ID of the user (str)
        user_name - The username of the user (str)
        user_full_name - The full name of the user (str)
        target_id - The ID of the song or playlist listened to (UUID)
        target_type - The type of the item listened to (LikeType)
    -------------------------------------------------------
    """
    try:
        # Update the listen count for the user and target item
        query = f"""
        INSERT INTO {UserListens.__tablename__} (user_id, target_id, target_type, listen_count)
        VALUES (%(user_id)s, %(target_id)s, %(target_type)s, 1)
        ON CONFLICT (user_id, target_id, target_type) 
        DO UPDATE SET listen_count = {UserListens.__tablename__}.listen_count + 1
        """
        params = {
            "user_id": user_id,
            "target_id": target_id,
            "target_type": target_type,
        }
        res = run(query=query, params=params)
        logger.info(f"Tracked listen for user {user_id} on {target_type} {target_id}")

        # Update recent listens for the user
        user = get_user(user_id)
        if user is None:
            logger.info(f"New user {user_id} detected, creating user record.")
            user = User(
                user_id=user_id,
                name=user_full_name,
                username=user_name,
                cover_art=random.choice(RANDOM_IMAGE_URLS),
                recently_played=[],
            )
        recent_listens = (
            OrderedDict(user.recently_played)
            if user and user.recently_played
            else OrderedDict()
        )
        if recent_listens.get(str(target_id)):
            recent_listens.move_to_end(str(target_id))
        else:
            recent_listens[str(target_id)] = str(target_type)

        # Keep only the most recent MAX_RECENT_LISTENS
        while len(recent_listens) > MAX_RECENT_LISTENS:
            recent_listens.popitem(last=False)
        logger.debug(
            f"Updated recent listens for user {user_id}: {list(recent_listens.items())}"
        )

        # Update the user's recent listens in the database
        query = f"""
        INSERT INTO {User.__tablename__}
        (person_id, user_id, name, username, cover_art, recently_played, created_at, updated_at)
        VALUES ( %(person_id)s, %(user_id)s, %(name)s, %(username)s, %(cover_art)s, %(recently_played)s::jsonb, NOW(), NOW())
        ON CONFLICT (person_id, user_id) 
        DO UPDATE SET 
            name = EXCLUDED.name,
            updated_at = NOW(),
            recently_played = %(recently_played)s::jsonb
        RETURNING *
        """
        params = {
            "person_id": user.person_id,
            "user_id": user.user_id,
            "name": user_full_name,
            "username": user_name,
            "cover_art": user.cover_art,
            "recently_played": json.dumps(
                [[str(k), v] for k, v in recent_listens.items()]
            ),
        }
        _ = upsert_one(query=query, params=params)
        logger.info(
            f"Updated recent listens for user {user_id}: {list(recent_listens.items())}"
        )
    except Exception as e:
        # THis is a non-critical operation, so we log the error but do not raise an exception
        logger.error(f"Error tracking user listen: {str(e)}")

    return None


def get_user_recent_listens(user_id: str) -> list[str]:
    """
    -------------------------------------------------------
    Get the list of recent listens for a user.
    -------------------------------------------------------
    Parameters:
         user_id - The ID of the user (str)
    Returns:
        A list of recent listens (list[str])
    -------------------------------------------------------
    """
    user = get_user(user_id)
    if user and user.recently_played:
        return [target_id for target_id, _ in user.recently_played]
    return []
