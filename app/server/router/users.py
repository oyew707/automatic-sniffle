"""
-------------------------------------------------------
API Router for User-related endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
from dotenv import load_dotenv
from uuid import UUID
from fastapi import APIRouter, status, Response, Request, HTTPException, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from app.db.schema import LikeType
from app.utils.logger import get_logger
from app.utils.recommendations import content_based_recommendation
from app.server.schema import (
    RecommendationsRequest,
    RecommendationsResponse,
)
from app.db.repository.user_repo import (
    get_user_liked_playlists,
    get_user_liked_songs,
    get_user_recent_listens,
    toggle_user_like,
)
from app.server.security import require_auth, verify_request

# Constants
WD = os.getcwd()
load_dotenv()
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
router = APIRouter()


def _parse_like_type(target_type: str) -> LikeType:
    """
    -------------------------------------------------------
    Parse a case-insensitive like target type path segment into a LikeType enum.
    -------------------------------------------------------
    Parameters:
       target_type - target type string ("song" or "playlist") (str)
    Returns:
       like_type - matching LikeType enum member (LikeType)
    -------------------------------------------------------
    """
    normalized = (target_type or "").strip().lower()
    if normalized == "song":
        return LikeType.SONG
    if normalized == "playlist":
        return LikeType.PLAYLIST
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid target_type. Must be 'song' or 'playlist'.",
    )


@router.post(
    "/api/recommendations",
    status_code=status.HTTP_200_OK,
    response_model=RecommendationsResponse,
)
def get_recommendations(
    payload: RecommendationsRequest,
    user_id: str = Depends(require_auth),
) -> RecommendationsResponse:
    """
    -------------------------------------------------------
    Generate recommendations based on the provided song IDs.
    -------------------------------------------------------
    Parameters:
        payload - recommendation request containing song IDs and count (RecommendationsRequest)
        user_id - authenticated Clerk user identifier (str)
    Returns:
        recommendations - recommended song IDs and algorithm label (RecommendationsResponse)
    -------------------------------------------------------
    """
    logger.info(
        f"Generating recommendations for song IDs: {payload.song_ids} with top_k={payload.num_recommendations}"
    )
    try:
        recent_listens = get_user_recent_listens(user_id)
    except Exception as e:
        logger.warning(f"Couldnt fetch user prev sessions: {e}")
        recent_listens = []
    try:
        song_ids, _ = content_based_recommendation(
            payload.song_ids,
            top_k=payload.num_recommendations,
            prev_sessions=recent_listens,
        )
    except Exception as e:
        logger.error(f"Error occurred while generating recommendations: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while generating recommendations",
        )
    return RecommendationsResponse(
        recommendations=song_ids, algorithm="collaborative filtering"
    )


@router.post(
    "/api/user/history",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_user_history(user_id: str = Depends(require_auth)):
    """
    -------------------------------------------------------
    Retrieve the listening history for the authenticated user.
    -------------------------------------------------------
    Parameters:
       user_id - authenticated Clerk user identifier (str)
    Returns:
       recent_listens - list of recently listened song IDs (JSONResponse)
    -------------------------------------------------------
    """
    try:
        recent_listens = get_user_recent_listens(user_id)
        return JSONResponse(content=recent_listens)
    except Exception as e:
        logger.error(f"Error occurred while fetching user history: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching user history",
        )


@router.post(
    "/api/user/preferences",
    status_code=status.HTTP_200_OK,
    response_class=Response,
    dependencies=[Depends(verify_request)],
)
def generate_song_stream(song_id: str, response: Response, request: Request):
    """
    -------------------------------------------------------
    Stream placeholder preference audio response for an authenticated user.
    -------------------------------------------------------
    Parameters:
       song_id - target song identifier (str)
       response - outgoing FastAPI response object (Response)
       request - incoming FastAPI request object (Request)
    Returns:
       chunks - byte stream generator (Iterator[bytes])
    -------------------------------------------------------
    """
    user_id = request.state.user_id
    if not user_id:
        logger.warning("Unauthenticated request for song stream")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User must be authenticated to generate songs",
        )
    response.headers["Content-Type"] = "audio/flac"
    response.headers["Content-Disposition"] = f"attachment; filename={song_id}.flac"
    response.headers["Cache-Control"] = "private, max-age=31536000"
    yield b""


@router.post(
    "/api/user/likes/{target_type}/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def like_item(
    target_type: str,
    item_id: str,
    user_id: str = Depends(require_auth),
):
    """
    -------------------------------------------------------
    Endpoint to like a song or playlist for the authenticated user.
    -------------------------------------------------------
    Parameters:
       target_type - the type of the item to like ("song" or "playlist") (str)
       item_id - the ID of the song or playlist to like (str)
       user_id - authenticated Clerk user identifier (str)
    -------------------------------------------------------
    """
    target_type_enum = _parse_like_type(target_type)
    try:
        toggle_user_like(user_id, UUID(item_id), target_type_enum, True)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid item_id",
        )
    except Exception as e:
        logger.error(f"Error occurred while liking item: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while liking item",
        )
    return None


@router.delete(
    "/api/user/likes/{target_type}/{item_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def unlike_item(
    target_type: str,
    item_id: str,
    user_id: str = Depends(require_auth),
):
    """
    -------------------------------------------------------
    Endpoint to unlike a song or playlist for the authenticated user.
    -------------------------------------------------------
    Parameters:
       target_type - the type of the item to unlike ("song" or "playlist") (str)
       item_id - the ID of the song or playlist to unlike (str)
       user_id - authenticated Clerk user identifier (str)
    -------------------------------------------------------
    """
    target_type_enum = _parse_like_type(target_type)
    try:
        toggle_user_like(user_id, UUID(item_id), target_type_enum, False)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid item_id",
        )
    except Exception as e:
        logger.error(f"Error occurred while unliking item: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while unliking item",
        )
    return None


@router.get(
    "/api/user/likes/{target_type}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_user_liked_items(
    target_type: str,
    user_id: str = Depends(require_auth),
):
    """
    -------------------------------------------------------
    Endpoint to retrieve the liked songs or playlists for the authenticated user.
    -------------------------------------------------------
    Parameters:
       target_type - the type of the items to retrieve ("song" or "playlist") (str)
       user_id - authenticated Clerk user identifier (str)
    Returns:
       liked_items - JSON response containing liked item IDs (JSONResponse)
    -------------------------------------------------------
    """
    target_type_enum = _parse_like_type(target_type)
    try:
        if target_type_enum == LikeType.SONG:
            liked_items = get_user_liked_songs(user_id)
        else:
            liked_items = get_user_liked_playlists(user_id)
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error occurred while fetching liked items: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching liked items",
        )
    return JSONResponse(content=jsonable_encoder(liked_items))
