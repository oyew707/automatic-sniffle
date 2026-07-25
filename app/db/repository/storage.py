"""
-------------------------------------------------------
Storage Repository
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
import os
from typing import Optional
from uuid import UUID
from psycopg2.extras import register_uuid
from botocore.exceptions import ClientError
from app.utils.logger import get_logger
from app.db.repository.song_repo import get_song
from app.db.repository.base_db import normalize_uuid
from app.db.conn import get_s3_client

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
register_uuid()
S3_BUCKET_NAME = "music-catalog"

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
        song_id = normalize_uuid(song_id)
        song = get_song(song_id=song_id)
        if not song or ( user_role != "admin" and song.meta.get("license") != "royalty-free" ):
            logger.debug(f"User with role {user_role} is not authorized to access song {song_id}.")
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