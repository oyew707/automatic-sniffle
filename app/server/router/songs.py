"""
-------------------------------------------------------
API Router for Song-related endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
import os
from app.db.repository.user_repo import track_user_listen
from app.db.schema import LikeType
from dotenv import load_dotenv
from fastapi import APIRouter, status, Response, Request, HTTPException, Depends
from app.utils.logger import get_logger
from fastapi.responses import JSONResponse
from app.db.repository.storage import get_song_audio_file
from app.db.repository.song_repo import (
    get_song,
    get_all_songs_index,
)
from app.utils.recommendations import content_based_recommendation
from app.server.security import verify_request

# Constants
WD = os.getcwd()
load_dotenv()
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
router = APIRouter()


@router.get(
    "/api/song/{song_id}/metadata",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_song_metadata(song_id: str, request: Request):
    """
    -------------------------------------------------------
    Retrieve metadata for a specific song.
    -------------------------------------------------------
    Parameters:
       song_id - ID of the song to retrieve (str)
    Returns:
      metadata - dictionary containing song metadata (dict)
    -------------------------------------------------------
    """
    try:
        logger.info(
            f"Fetching metadata for song with ID: {song_id}",
        )
        res = get_song(song_id=song_id)
        if res is None:
            logger.error(
                f"Song with ID {song_id} not found",
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Song not found"
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while fetching song metadata: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching song metadata",
        )

    return res


@router.get(
    "/api/stream/{song_id}",
    status_code=status.HTTP_200_OK,
    response_class=Response,
    dependencies=[Depends(verify_request)],
)
def get_song_file(song_id: str, response: Response, request: Request):
    """
    -------------------------------------------------------
    Retrieve a specific song.
    -------------------------------------------------------
    Parameters:
        song_id - ID of the song to retrieve (str)
    Returns:
      audio_file - binary content of the song (bytes)
    -------------------------------------------------------
    """
    user_id = request.state.user_id
    user_role = (
        request.state.user_payload.get("role") if request.state.user_payload else None
    )
    try:
        audio_file = get_song_audio_file(user_role, song_id)
        if audio_file is None:
            logger.error(
                f"Song with ID {song_id} not found",
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Song Audio file not found",
            )
        # Track the listen for the user
        track_user_listen(
            user_id=user_id,
            user_name=request.state.user_name,
            user_full_name=request.state.full_name,
            target_id=song_id,
            target_type=LikeType.SONG,
        )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while fetching song: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching song",
        )

    response.headers["Content-Type"] = "audio/flac"
    response.headers["Content-Disposition"] = f"attachment; filename={song_id}.flac"
    response.headers["Cache-Control"] = "private, max-age=31536000"
    return Response(
        content=audio_file,
        media_type="audio/flac",
        headers={"Content-Disposition": f"attachment; filename={song_id}.flac"},
    )


@router.get("/api/songs", status_code=status.HTTP_200_OK, response_class=JSONResponse)
def get_songs_index():
    """
    -------------------------------------------------------
    Retrieve the index of all songs.
    -------------------------------------------------------
    Returns:
      songs_index - list of all songs (list of dict)
    -------------------------------------------------------
    """
    try:
        songs_index = get_all_songs_index()
        return songs_index
    except Exception as e:
        logger.error(
            f"Error occurred while fetching songs index: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching songs index",
        )
