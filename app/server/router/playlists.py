"""
-------------------------------------------------------
API Router for Playlist-related endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""

# Imports
import os
from typing import Optional
from uuid import UUID
from app.db.schema import Playlist
from dotenv import load_dotenv
from fastapi import APIRouter, status, Request, HTTPException, Depends
from app.utils.logger import get_logger
from fastapi.responses import JSONResponse
from app.db.repository import (
    AccessDeniedError,
    get_song,
    get_playlist_db,
    get_all_playlists_index,
    create_playlist,
    get_songs_in_playlist,
    add_song_to_playlist,
    normalize_user_id,
    remove_song_from_playlist,
    reorder_song_in_playlist,
    delete_playlist,
)
from app.server.router.songs import serialize_song_for_response
from app.server.schema import (
    CreatePlaylistRequest,
    AddSongToPlaylistRequest,
    MoveSongInPlaylistRequest,
    UpdatePlaylistRequest,
)
from app.server.security import require_auth, verify_request

# Constants
WD = os.getcwd()
load_dotenv()
logger = get_logger(__name__, "info")
router = APIRouter()


def _get_actor(request: Request) -> tuple[Optional[UUID], Optional[str]]:
    """
    -------------------------------------------------------
    Extract normalized user UUID (None for guests) and role from request.state.
    -------------------------------------------------------
    Parameters:
       request - incoming FastAPI request object (Request)
    Returns:
       result - returned value (tuple[Optional[UUID], Optional[str]])
    -------------------------------------------------------
    """
    user_id = getattr(request.state, "user_id", None)
    user_uuid = getattr(request.state, "user_uuid", None)
    if user_uuid is None and user_id:
        user_uuid = normalize_user_id(user_id)
    if getattr(request.state, "is_admin", False):
        user_role = "admin"
    else:
        payload = getattr(request.state, "user_payload", None)
        user_role = getattr(request.state, "user_role", None) or (
            payload.get("role") if isinstance(payload, dict) else None
        )
    return user_uuid, user_role


@router.get(
    "/api/playlist/{playlist_id}",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    dependencies=[Depends(verify_request)],
)
def get_playlist_songs(playlist_id: str, request: Request):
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
    user_uuid, user_role = _get_actor(request)
    try:
        logger.info(
            f"Fetching songs for playlist with ID: {playlist_id}",
        )
        res = get_songs_in_playlist(user_uuid, user_role, playlist_id)
        if len(res) == 0:
            raise HTTPException(
                status_code=status.HTTP_501_NOT_IMPLEMENTED,
                detail="Album not implemented yet",
            )
    except AccessDeniedError as ade:
        logger.error(
            f"Access denied for user {user_uuid} to playlist {playlist_id}: {str(ade)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to the requested playlist",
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

    return [serialize_song_for_response(song) for song in res]


@router.get(
    "/api/playlist/{playlist_id}/metadata",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    dependencies=[Depends(verify_request)],
)
def get_playlist_metadata(playlist_id: str, request: Request):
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
    user_uuid, user_role = _get_actor(request)
    try:
        logger.info(
            f"Fetching metadata for playlist with ID: {playlist_id}",
        )
        res = get_playlist_db(user_uuid, user_role, playlist_id)
        if res is None:
            logger.error(
                f"Playlist with ID {playlist_id} not found",
            )
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Playlist not found"
            )
    except AccessDeniedError as ade:
        logger.error(
            f"Access denied for user {user_uuid} to playlist {playlist_id}: {str(ade)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to the requested playlist",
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
    "/api/playlists",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
    dependencies=[Depends(verify_request)],
)
def get_playlist_index(request: Request):
    """
    -------------------------------------------------------
    Retrieve the index of all playlists.
    -------------------------------------------------------
    Returns:
      playlists_index - list of all playlists (list of dict)
    -------------------------------------------------------
    """
    user_uuid, user_role = _get_actor(request)
    try:
        playlists_index = get_all_playlists_index(user_uuid, user_role)
        return playlists_index
    except Exception as e:
        logger.error(
            f"Error occurred while fetching playlists index: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching playlists index",
        )


@router.post(
    "/api/playlist",
    status_code=status.HTTP_201_CREATED,
    response_class=JSONResponse,
    dependencies=[Depends(require_auth)],
)
def create_playlist_endpoint(payload: CreatePlaylistRequest, request: Request):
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
    user_uuid, _ = _get_actor(request)
    if user_uuid is None:
        logger.warning("Unauthenticated request to create playlist")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User must be authenticated to create a playlist",
        )
    try:
        playlist = Playlist(
            name=payload.playlist_name,
            description=payload.description,
            user_ids=[user_uuid],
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
    dependencies=[Depends(verify_request)],
)
def update_playlist_metadata_endpoint(
    playlist_id: str, payload: UpdatePlaylistRequest, request: Request
):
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
    user_uuid, user_role = _get_actor(request)
    try:
        existing_playlist = get_playlist_db(user_uuid, user_role, playlist_id)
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
    except AccessDeniedError as ade:
        logger.error(
            f"Access denied for user {user_uuid} to update playlist {playlist_id}: {str(ade)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to update the requested playlist",
        )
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
    dependencies=[Depends(verify_request)],
)
def delete_playlist_endpoint(playlist_id: str, request: Request):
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
    user_uuid, user_role = _get_actor(request)
    try:
        existing_playlist = get_playlist_db(user_uuid, user_role, playlist_id)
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
    except AccessDeniedError as ade:
        logger.error(
            f"Access denied for user {user_uuid} to delete playlist {playlist_id}: {str(ade)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to delete the requested playlist",
        )
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        logger.error(f"Error occurred while deleting playlist: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while deleting playlist",
        )


@router.post(
    "/api/playlist/{playlist_id}/songs",
    status_code=status.HTTP_201_CREATED,
    response_class=JSONResponse,
    dependencies=[Depends(verify_request)],
)
def add_song_to_playlist_endpoint(
    playlist_id: str, payload: AddSongToPlaylistRequest, request: Request
):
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
    user_uuid, user_role = _get_actor(request)
    try:
        playlist = get_playlist_db(user_uuid, user_role, playlist_id=playlist_id)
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
    except AccessDeniedError as ade:
        logger.error(
            f"Access denied for user {user_uuid} to add song to playlist {playlist_id}: {str(ade)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to add song to the requested playlist",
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
    dependencies=[Depends(verify_request)],
)
def remove_song_from_playlist_endpoint(
    playlist_id: str, song_id: str, request: Request
):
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
    user_uuid, user_role = _get_actor(request)
    try:
        playlist = get_playlist_db(user_uuid, user_role, playlist_id=playlist_id)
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
    except AccessDeniedError as ade:
        logger.error(
            f"Access denied for user {user_uuid} to remove song from playlist {playlist_id}: {str(ade)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to remove song from the requested playlist",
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
    dependencies=[Depends(verify_request)],
)
def reorder_song_endpoint(
    playlist_id: str, payload: MoveSongInPlaylistRequest, request: Request
):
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
    user_uuid, user_role = _get_actor(request)
    try:
        new_position = reorder_song_in_playlist(
            user_id=user_uuid,
            user_role=user_role,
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
    except AccessDeniedError as ade:
        logger.error(
            f"Access denied for user {user_uuid} to reorder song in playlist {playlist_id}: {str(ade)}"
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to reorder song in the requested playlist",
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
