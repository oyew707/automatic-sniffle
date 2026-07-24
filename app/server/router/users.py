"""
-------------------------------------------------------
API Router for User-related endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
import os
from dotenv import load_dotenv
from uuid import UUID
from fastapi import APIRouter, status, Response, Request, HTTPException, Depends
from fastapi.responses import JSONResponse
from app.db.schema import LikeType
from app.utils.logger import get_logger
from app.utils.recommendations import content_based_recommendation
from app.server.schema import (
    RecommendationsRequest,
    RecommendationsResponse,
)
from app.db.repository.user_repo import get_user_recent_listens
from app.server.security import verify_request
from app.db.repository.user_repo import toggle_user_like

# Constants
WD = os.getcwd()
load_dotenv()
logger = get_logger(__name__, "info")
router = APIRouter()


@router.post(
    "/api/recommendations",
    status_code=status.HTTP_200_OK,
    response_model=RecommendationsResponse,
    dependencies=[Depends(verify_request)],
)
def get_recommendations(
    payload: RecommendationsRequest, request: Request
) -> RecommendationsResponse:
    """
    -------------------------------------------------------
    Generate recommendations based on the provided song IDs.
    -------------------------------------------------------
    Parameters:
        song_ids - list of song IDs to base recommendations on (list[str])
        num_recommendations - number of recommendations to generate (int, default: 20)
    Returns:
        recommendations - list of recommended song IDs (list[str])
        algorithm - name of the recommendation algorithm used (str)
    -------------------------------------------------------
    """
    logger.info(
        f"Generating recommendations for song IDs: {payload.song_ids} with top_k={payload.num_recommendations}"
    )
    user_id = request.state.user_id
    if not user_id:
        logger.warning("Unauthenticated request for recommendations")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User must be authenticated to get recommendations",
        )
    try:
        song_ids, _ = content_based_recommendation(
            payload.song_ids, top_k=payload.num_recommendations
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
    dependencies=[Depends(verify_request)],
)
def get_user_history(request: Request):
    """
    -------------------------------------------------------
    [Function Description]
    -------------------------------------------------------
    Parameters:
      [parameter name - parameter description (parameter type and constraints)]
      Returns:
      [return value name - return value description (return value type)]
    -------------------------------------------------------
    """
    user_id = request.state.user_id
    if not user_id:
        logger.warning("Unauthenticated request for user history")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User must be authenticated to get history",
        )
    try:
        recent_listens = get_user_recent_listens(UUID(user_id))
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
    [Function Description]
    -------------------------------------------------------
    Parameters:
      [parameter name - parameter description (parameter type and constraints)]
    Returns:
      [return value name - return value description (return value type)]
    -------------------------------------------------------
    """
    user_id = request.state.user_id
    user_role = (
        request.state.user_payload.get("role") if request.state.user_payload else None
    )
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
    "/api/user/likes/{target_type}/{song_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_request)],
)
def like_item(target_type: LikeType, song_id: str, request: Request):
    """
    -------------------------------------------------------
    Endpoint to like a song or playlist for the authenticated user.
    -------------------------------------------------------
    Parameters:
      target_type - the type of the item to like (LikeType)
      song_id - the ID of the song or playlist to like (str)
      request - the FastAPI request object
    -------------------------------------------------------
    """
    user_id = request.state.user_id
    if not user_id:
        logger.warning("Unauthenticated request to like an item")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized"
        )

    toggle_user_like(UUID(user_id), UUID(song_id), target_type, True)
    return None


@router.delete(
    "/api/user/likes/{target_type}/{song_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_request)],
)
def unlike_item(target_type: LikeType, song_id: str, request: Request):
    """
    -------------------------------------------------------
    Endpoint to unlike a song or playlist for the authenticated user.
    -------------------------------------------------------
    Parameters:
      target_type - the type of the item to unlike (LikeType)
      song_id - the ID of the song or playlist to unlike (str)
      request - the FastAPI request object
    -------------------------------------------------------
    """
    user_id = request.state.user_id
    if not user_id:
        logger.warning("Unauthenticated request to unlike an item")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Unauthorized"
        )

    toggle_user_like(UUID(user_id), UUID(song_id), target_type, False)
    return None
