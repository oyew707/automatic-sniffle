"""
-------------------------------------------------------
API Endpoints for the Automatic Sniffle Application
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
import os
from dotenv import load_dotenv
from fastapi import APIRouter, status, Response
from app.utils.logger import get_logger
from fastapi.responses import PlainTextResponse, JSONResponse

# Constants
WD = os.getcwd()
load_dotenv()
logger = get_logger(__name__, "info")
router = APIRouter()


@router.get("/", status_code=status.HTTP_200_OK)
def read_root():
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
    logger.info("Hit Endpoint")
    return {"Hello": "World"}

@router.get("/robots.txt", response_class=PlainTextResponse, status_code=status.HTTP_200_OK)
def get_robots_txt():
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
    robot_file = os.path.join(WD, "docs/robots.txt")
    with open(robot_file, "+r") as fp:
        contents = fp.readlines()
    return "\n".join(contents)


@router.get("/api/playlist/{playlist_id}", status_code=status.HTTP_200_OK, response_class=JSONResponse)
def get_playlist(playlist_id: str):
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
    pass
    return {}
 
 
@router.get("/api/song/{song_id}/metadata", status_code=status.HTTP_200_OK, response_class=JSONResponse)
def get_song_metadata(song_id: str):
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
    pass
    return {}

@router.get("/api/stream/{song_id}", status_code=status.HTTP_200_OK, response_class=Response)
def get_song(song_id: str, response: Response):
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
    response.headers["Content-Type"] = "audio/flac"
    response.headers["Content-Disposition"] = f"attachment; filename={song_id}.flac"
    response.headers["Cache-Control"] = "private, max-age=31536000"
    return Response(content=b"", media_type="audio/flac", content_disposition=f"attachment; filename={song_id}.flac")


@router.post("/api/recommendations", status_code=status.HTTP_200_OK, response_class=JSONResponse)
def get_recommendations(song_ids: list[str], num_recommendations: int = 20) -> list[str]:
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
    pass
    return {
       "recommendations": [],
       "algorithm": "collaborative filtering"
    }
    
@router.post("/api/auth/login", status_code=status.HTTP_200_OK, response_class=JSONResponse)
def authentication(username: str, password: str):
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
    return {
      "access_token": "fake_access_token",
      "refresh_token": "fake_refresh_token",
      "expires_in": 3600,
    }
    
@router.post("/api/user/history", status_code=status.HTTP_200_OK, response_class=JSONResponse)
def get_user_history(username: str):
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
    pass
    return {
      "history": [],
      "total_listens": 0
    }
    
@router.post("/api/user/preferences", status_code=status.HTTP_200_OK, response_class=Response)
def generate_song_stream(song_id: str, response: Response):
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
    response.headers["Content-Type"] = "audio/flac"
    response.headers["Content-Disposition"] = f"attachment; filename={song_id}.flac"
    response.headers["Cache-Control"] = "private, max-age=31536000"
    yield b""