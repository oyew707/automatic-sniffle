"""
-------------------------------------------------------
Root level endpoint for the Automatic Sniffle API.
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
from dotenv import load_dotenv
from fastapi import APIRouter, status, HTTPException
from fastapi.encoders import jsonable_encoder
from app.db.repository.song_repo import get_trending_songs
from app.db.repository.playlist_repo import get_trending_playlists
from app.db.repository.artist_repo import get_trending_artists
from app.server.router.songs import _rewrite_cover_art
from app.utils.logger import get_logger
from fastapi.responses import JSONResponse, PlainTextResponse

# Constants
WD = os.getcwd()
load_dotenv()
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
router = APIRouter()


@router.get("/api/health", status_code=status.HTTP_200_OK)
def health_check():
    """
    -------------------------------------------------------
    Retrieve service health status.
    -------------------------------------------------------
    Returns:
      status - service health status payload (dict)
    -------------------------------------------------------
    """
    return {"status": "ok"}


@router.get("/", status_code=status.HTTP_200_OK)
def read_root():
    """
    -------------------------------------------------------
    Retrieve the root endpoint.
    -------------------------------------------------------
    Returns:
      message - greeting message (dict)
    -------------------------------------------------------
    """
    logger.info("Hit Endpoint")
    return {"Hello": "World"}


@router.get(
    "/robots.txt", response_class=PlainTextResponse, status_code=status.HTTP_200_OK
)
def get_robots_txt():
    """
    -------------------------------------------------------
    Retrieve the contents of the robots.txt file.
    -------------------------------------------------------
    Returns:
      robots_txt - contents of the robots.txt file (str)
    -------------------------------------------------------
    """
    logger.info(
        "Getting robots.txt file",
    )
    try:
        robot_file = os.path.join(WD, "docs/robots.txt")
        with open(robot_file, "+r") as fp:
            contents = fp.readlines()
    except Exception as e:
        logger.error(
            f"Error occurred while fetching robots.txt file: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching robots.txt file",
        )
    return "\n".join(contents)


@router.get(
    "/api/trending/{target_type}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_trending(limit: int = 10, target_type: str = "song") -> list[dict[str, str]]:
    """
    -------------------------------------------------------
    Fetches trending songs based on the number of listens.
    -------------------------------------------------------
    Parameters:
       limit - The maximum number of trending songs to fetch (int)
    Returns:
       songs - The fetched trending songs (list[dict])
    -------------------------------------------------------
    """
    try:
        if target_type == "song":
            trending_items = [
                {
                    **item,
                    "cover_art": _rewrite_cover_art(
                        item.get("id"), item.get("cover_art")
                    ),
                }
                for item in get_trending_songs(limit=limit)
            ]
        elif target_type == "playlist":
            trending_items = get_trending_playlists(limit=limit)
        elif target_type == "artist":
            trending_items = get_trending_artists(limit=limit)
        else:
            logger.error(f"Invalid target_type: {target_type}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid target_type: {target_type}",
            )
    except HTTPException as e:
        raise e
    except Exception as e:
        logger.error(f"Error occurred while fetching trending items: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching trending items",
        )
    return JSONResponse(
        content=jsonable_encoder(trending_items), status_code=status.HTTP_200_OK
    )
