"""
-------------------------------------------------------
API Endpoints for the Automatic Sniffle Application
TODO :
- Sanitize output to only include relevant fields (e.g., song_id, title, album, etc.)
- Add request Id to loggers to enable traceability
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
import os
from dotenv import load_dotenv
from fastapi import APIRouter, status, Response, Request, HTTPException
from app.utils.logger import get_logger
from fastapi.responses import PlainTextResponse, JSONResponse
from app.db.repository import (
    get_songs_by_artist,
    get_songs_by_album,
    get_song_audio_file,
    get_song,
    get_playlist_db,
    get_artist,
    get_all_songs_index,
    get_all_playlists_index,
    get_all_artists_index,
)
from app.utils.recommendations import content_based_recommendation

# Constants
WD = os.getcwd()
load_dotenv()
logger = get_logger(__name__, "info")
router = APIRouter()


def verify_request(request: Request):
    """
    -------------------------------------------------------
    Verify the request has a request ID and is authenticated.
    -------------------------------------------------------
    Parameters:
      request - incoming request object (Request)
    """
    if not request.headers.get("X-Request-ID"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Request ID is missing"
        )
    # TODO: Add authentication logic here
    return True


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
            "Error occurred while fetching robots.txt file",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching robots.txt file",
        )
    return "\n".join(contents)


@router.get(
    "/api/playlist/{playlist_id}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_playlist_songs(playlist_id: str):
    """
    -------------------------------------------------------
    Retrieve playlist songs in a playlist.
    -------------------------------------------------------
    Parameters:
       playlist_id - ID of the playlist to retrieve (str)
    Returns:
      songs - list of songs in the playlist (list of dict)
    -------------------------------------------------------
    """
    try:
        logger.info(
            f"Fetching songs for playlist with ID: {playlist_id}",
        )
        res = get_songs_by_album(playlist_id)
        if len(res) == 0:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="Album not implemented yet",
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(
            "Error occurred while fetching playlist songs",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching playlist songs",
        )

    return res


@router.get(
    "/api/artist/{artist_id}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_artist_songs(artist_id: str):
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
        logger.error(
            "Error occurred while fetching artist songs",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching artist songs",
        )
    return res


@router.get(
    "/api/song/{song_id}/metadata",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_song_metadata(song_id: str):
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
        res = get_song(song_id)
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
        logger.error(
            "Error occurred while fetching song metadata",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching song metadata",
        )

    return res.model_dump()


@router.get(
    "/api/playlist/{playlist_id}/metadata",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_playlist_metadata(playlist_id: str):
    """
    -------------------------------------------------------
    Retrieve metadata for a specific playlist.
    -------------------------------------------------------
    Parameters:
       playlist_id - ID of the playlist to retrieve (str)
    Returns:
      metadata - dictionary containing playlist metadata (dict)
    -------------------------------------------------------
    """
    try:
        logger.info(
            f"Fetching metadata for playlist with ID: {playlist_id}",
        )
        res = get_playlist_db(playlist_id=playlist_id)
        if res is None:
            logger.error(
                f"Playlist with ID {playlist_id} not found",
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Playlist not found"
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(
            "Error occurred while fetching playlist metadata",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching playlist metadata",
        )

    return res.model_dump() if res else {}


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
        res = get_artist(artist_id)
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
        logger.error(
            "Error occurred while fetching artist metadata",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching artist metadata",
        )

    return res.model_dump()


@router.get(
    "/api/stream/{song_id}", status_code=status.HTTP_200_OK, response_class=Response
)
def get_song_file(song_id: str, response: Response):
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
    try:
        audio_file = get_song_audio_file(song_id)
        if audio_file is None:
            logger.error(
                f"Song with ID {song_id} not found",
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Song Audio file not found",
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(
            "Error occurred while fetching song",
            extra={"error": str(e)},
        )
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
        content_disposition=f"attachment; filename={song_id}.flac",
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
            "Error occurred while fetching songs index",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching songs index",
        )


@router.get(
    "/api/playlists", status_code=status.HTTP_200_OK, response_class=JSONResponse
)
def get_playlist_index():
    """
    -------------------------------------------------------
    Retrieve the index of all playlists.
    -------------------------------------------------------
    Returns:
      playlists_index - list of all playlists (list of dict)
    -------------------------------------------------------
    """
    try:
        playlists_index = get_all_playlists_index()
        return playlists_index
    except Exception as e:
        logger.error(
            "Error occurred while fetching playlists index",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching playlists index",
        )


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
            "Error occurred while fetching artists index",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching artists index",
        )


@router.post(
    "/api/recommendations", status_code=status.HTTP_200_OK, response_class=JSONResponse
)
def get_recommendations(
    song_ids: list[str], num_recommendations: int = 20
) -> list[str]:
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
        f"Generating recommendations for song IDs: {song_ids} with top_k={num_recommendations}"
    )
    try:
        song_ids, _ = content_based_recommendation(song_ids, top_k=num_recommendations)
    except Exception as e:
        logger.error(
            "Error occurred while generating recommendations",
            extra={"error": str(e)},
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while generating recommendations",
        )
    return {"recommendations": song_ids, "algorithm": "collaborative filtering"}


@router.post(
    "/api/auth/login", status_code=status.HTTP_200_OK, response_class=JSONResponse
)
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


@router.post(
    "/api/user/history", status_code=status.HTTP_200_OK, response_class=JSONResponse
)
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
    return {"history": [], "total_listens": 0}


@router.post(
    "/api/user/preferences", status_code=status.HTTP_200_OK, response_class=Response
)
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
