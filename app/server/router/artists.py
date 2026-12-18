"""
-------------------------------------------------------
API Router for Artist-related endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
from dotenv import load_dotenv
from fastapi import APIRouter, status, Request, HTTPException
from app.utils.logger import get_logger
from fastapi.responses import JSONResponse
from app.db.repository.artist_repo import (
    get_songs_by_artist,
    get_artist,
    get_all_artists_index,
)
from app.server.router.songs import serialize_song_for_response


# Constants
WD = os.getcwd()
load_dotenv()
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
router = APIRouter()


@router.get(
    "/api/artist/{artist_id}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_artist_songs(artist_id: str, request: Request):
    """
    -------------------------------------------------------
    Retrieve artist songs.
    -------------------------------------------------------
    Parameters:
       artist_id - ID of the artist to retrieve (str)
    Returns:
      songs - list of songs by the artist (list of dict)
    -------------------------------------------------------
    """
    try:
        logger.info(
            f"Fetching songs for artist with ID: {artist_id}",
        )
        res = get_songs_by_artist(artist_id)
        if len(res) == 0:
            logger.error(
                f"No songs found for Artist with ID {artist_id}",
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No songs found for Artist",
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while fetching artist songs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching artist songs",
        )
    return [serialize_song_for_response(song) for song in res]


@router.get(
    "/api/artist/{artist_id}/metadata",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_artist_metadata(artist_id: str):
    """
    -------------------------------------------------------
    Retrieve metadata for a specific artist.
    -------------------------------------------------------
    Parameters:
       artist_id - ID of the artist to retrieve (str)
    Returns:
      metadata - dictionary containing artist metadata (dict)
    -------------------------------------------------------
    """
    try:
        logger.info(
            f"Fetching metadata for artist with ID: {artist_id}",
        )
        res = get_artist(artist_id=artist_id)
        if res is None:
            logger.error(
                f"Artist with ID {artist_id} not found",
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Artist not found"
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while fetching artist metadata: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching artist metadata",
        )

    return res.model_dump()


@router.get("/api/artists", status_code=status.HTTP_200_OK, response_class=JSONResponse)
def get_artist_index():
    """
    -------------------------------------------------------
    Retrieve the index of all artists.
    -------------------------------------------------------
    Returns:
      artists_index - list of all artists (list of dict)
    -------------------------------------------------------
    """
    logger.info("Fetching artist index")
    try:
        artists_index = get_all_artists_index()
        return artists_index
    except Exception as e:
        logger.error(
            f"Error occurred while fetching artists index: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching artists index",
        )
