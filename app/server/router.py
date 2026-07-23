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
from app.db.schema import Playlist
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
    create_playlist,
    get_songs_in_playlist,
    add_song_to_playlist,
    remove_song_from_playlist,
    reorder_song_in_playlist,
    delete_playlist,
)
from app.utils.recommendations import content_based_recommendation
from app.server.schema import (
    RecommendationsRequest,
    RecommendationsResponse,
    CreatePlaylistRequest,
    AddSongToPlaylistRequest,
    MoveSongInPlaylistRequest,
    UpdatePlaylistRequest,
)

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
            f"Error occurred while fetching robots.txt file: {str(e)}",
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
            f"Error occurred while fetching playlist songs: {str(e)}",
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
        logger.error(f"Error occurred while fetching artist songs: {str(e)}")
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

    return res.meta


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
        logger.error(f"Error occurred while fetching playlist metadata: {str(e)}")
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
            f"Error occurred while fetching playlists index: {str(e)}",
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
            f"Error occurred while fetching artists index: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching artists index",
        )


@router.post(
    "/api/recommendations",
    status_code=status.HTTP_200_OK,
    response_model=RecommendationsResponse,
)
def get_recommendations(payload: RecommendationsRequest) -> RecommendationsResponse:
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


@router.post(
    "/api/playlist", status_code=status.HTTP_201_CREATED, response_class=JSONResponse
)
def create_playlist_endpoint(payload: CreatePlaylistRequest):
    """
    -------------------------------------------------------
    Create a new playlist.
    -------------------------------------------------------
    Parameters:
        payload - request payload containing playlist details (CreatePlaylistRequest)
    Returns:
        playlist - created playlist details (dict)
    -------------------------------------------------------
    """
    try:
        playlist = Playlist(
            name=payload.playlist_name,
            description=payload.description,
            user_ids=payload.user_ids,
            is_album=False,  # Assuming new playlists are not albums
        )
        created_playlist = create_playlist(playlist)
        if created_playlist is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create playlist",
            )
        return created_playlist.model_dump()
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while creating playlist: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while creating playlist",
        )


@router.patch(
    "/api/playlist/{playlist_id}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def update_playlist_metadata_endpoint(playlist_id: str, payload: UpdatePlaylistRequest):
    """
    -------------------------------------------------------
    Update metadata for an existing playlist.
    -------------------------------------------------------
    Parameters:
        playlist_id - ID of the playlist to update (str)
        payload - request payload containing updated playlist details (UpdatePlaylistRequest)
    Returns:
        playlist - updated playlist details (dict)
    -------------------------------------------------------
    """
    try:
        existing_playlist = get_playlist_db(playlist_id)
        if existing_playlist is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Playlist not found",
            )

        # Update the playlist metadata
        if payload.name is not None:
            existing_playlist.name = payload.name
        if payload.description is not None:
            existing_playlist.description = payload.description
        if payload.is_public is not None:
            existing_playlist.public = payload.is_public

        updated_playlist = create_playlist(existing_playlist)
        if updated_playlist is None:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to update playlist metadata",
            )

        return updated_playlist.model_dump()
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while updating playlist metadata: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while updating playlist metadata",
        )

@router.delete(
    "/api/playlist/{playlist_id}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def delete_playlist_endpoint(playlist_id: str):
    """
    -------------------------------------------------------
    Delete an existing playlist.
    -------------------------------------------------------
    Parameters:
        playlist_id - ID of the playlist to delete (str)
    Returns:
        message - confirmation message (dict)
    -------------------------------------------------------
    """
    try:
        existing_playlist = get_playlist_db(playlist_id)
        if existing_playlist is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Playlist not found",
            )
        elif existing_playlist.is_album:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot delete an album",
            )

        delete_playlist(playlist_id)
        return {"message": f"Playlist with ID {playlist_id} has been deleted."}
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while deleting playlist: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while deleting playlist",
        )


@router.get(
    "/api/playlist/{playlist_id}/songs",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_songs_in_playlist(playlist_id: str):
    """
    -------------------------------------------------------
    Retrieve all songs in a specific playlist in order.
    -------------------------------------------------------
    Parameters:
        playlist_id - ID of the playlist to retrieve songs from (str)
    Returns:
        songs - list of songs in the playlist (list)
    -------------------------------------------------------
    """
    try:
        playlist = get_playlist_db(playlist_id=playlist_id)
        if playlist is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Playlist not found"
            )
        songs = get_songs_in_playlist(playlist_id)
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while fetching playlist songs: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching playlist songs",
        )
    return [song.model_dump() for song in songs]


@router.post(
    "/api/playlist/{playlist_id}/songs",
    status_code=status.HTTP_201_CREATED,
    response_class=JSONResponse,
)
def add_song_to_playlist_endpoint(playlist_id: str, payload: AddSongToPlaylistRequest):
    """
    -------------------------------------------------------
    Add a song to a specific playlist at a given position.
    -------------------------------------------------------
    Parameters:
        playlist_id - ID of the playlist to add the song to (str)
        payload - request payload containing song ID and position (AddSongToPlaylistRequest)
    Returns:
        message - confirmation message (dict)
    -------------------------------------------------------
    """
    try:
        playlist = get_playlist_db(playlist_id=playlist_id)
        if playlist is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Playlist not found"
            )
        if playlist.is_album:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot add songs to an album playlist",
            )
        song = get_song(song_id=payload.song_id)
        if song is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Song not found"
            )
        success = add_song_to_playlist(playlist_id, payload.song_id, payload.position)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to add song to playlist",
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while adding song to playlist: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while adding song to playlist",
        )


@router.delete(
    "/api/playlist/{playlist_id}/songs/{song_id}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def remove_song_from_playlist_endpoint(playlist_id: str, song_id: str):
    """
    -------------------------------------------------------
    Remove a song from a specific playlist.
    -------------------------------------------------------
    Parameters:
        playlist_id - ID of the playlist to remove the song from (str)
        song_id - ID of the song to be removed (str)
    Returns:
        message - confirmation message (dict)
    -------------------------------------------------------
    """
    try:
        playlist = get_playlist_db(playlist_id=playlist_id)
        if playlist is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Playlist not found"
            )
        if playlist.is_album:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot remove songs from an album playlist",
            )
        success = remove_song_from_playlist(playlist_id, song_id)
        if not success:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Song not found in playlist",
            )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while removing song from playlist: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while removing song from playlist",
        )


@router.patch(
    "/api/playlist/{playlist_id}/songs/position",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def reorder_song_endpoint(playlist_id: str, payload: MoveSongInPlaylistRequest):
    """
    -------------------------------------------------------
    Reorder a song within a specific playlist.
    -------------------------------------------------------
    Parameters:
        playlist_id - ID of the playlist to reorder the song in (str)
        payload - request payload containing song ID and new position details (MoveSongInPlaylistRequest)
    Returns:
        message - confirmation message (dict)
    -------------------------------------------------------
    """
    try:
        new_position = reorder_song_in_playlist(
            playlist_id=playlist_id,
            song_id=payload.song_id,
            before_song_id=payload.before_song_id,
            after_song_id=payload.after_song_id,
        )
        if new_position is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not reorder song — check that all song IDs exist in the playlist",
            )
    except HTTPException as http_exc:
        raise http_exc
    except AssertionError as ve:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(ve))
    except Exception as e:
        logger.error(f"Error occurred while reordering song: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while reordering song",
        )
    return {"position": new_position}
