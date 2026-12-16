"""
-------------------------------------------------------
API Router for Song-related endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
from typing import Any
from dotenv import load_dotenv
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.responses import JSONResponse, RedirectResponse, StreamingResponse

from app.db.repository import (
    AI_ARTIST_USERNAME,
    InvalidRangeError,
    get_all_songs_index,
    get_artist,
    get_generated_songs_for_user,
    get_object_bytes,
    get_song,
    get_song_audio_stream,
    get_song_embedding,
    normalize_user_id,
    normalize_uuid,
)
from app.db.repository.user_repo import track_user_listen
from app.db.schema import LikeType, Song, normalize_lyrics
from app.queue.sniffle_tasks import (
    enqueue_missing_tasks_for_song,
    enqueue_song_generation,
    list_user_generation_jobs,
)
from app.server.schema import (
    GenerateSongRequest,
    GenerateSongResponse,
    GeneratedFeedResponse,
)
from app.server.security import require_auth
from app.utils.logger import get_logger

WD = os.getcwd()
load_dotenv()
logger = get_logger(__name__, "info")
router = APIRouter()


def _meta_to_dict(meta: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Return a mutable dictionary copy of song metadata.
    -------------------------------------------------------
    Parameters:
       meta - metadata model or dictionary (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    if meta is None:
        return {}
    if isinstance(meta, dict):
        return dict(meta)
    if hasattr(meta, "model_dump"):
        return meta.model_dump()
    return dict(meta)


def _rewrite_cover_art(song_id: Any, cover_art: Any) -> Any:
    """
    -------------------------------------------------------
    Convert internal s3:// cover art URIs to public API proxy URLs.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (Any)
       cover_art - cover art (Any)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    if isinstance(cover_art, str) and cover_art.startswith("s3://"):
        return f"/api/songs/{song_id}/cover"
    return cover_art


def _best_effort_enqueue_missing(song: Song) -> list[str]:
    """
    -------------------------------------------------------
    Best-effort enqueue of missing enrichment tasks for a song.
    -------------------------------------------------------
    Parameters:
       song - song model instance (Song)
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    try:
        embedding = get_song_embedding(song.song_id)
        ai_artist = get_artist(username=AI_ARTIST_USERNAME)
        is_ai_artist = bool(
            ai_artist and ai_artist.person_id in (song.artist_ids or [])
        )
        return enqueue_missing_tasks_for_song(
            song.song_id,
            song.meta,
            embedding,
            is_ai_artist=is_ai_artist,
        )
    except Exception as exc:
        logger.warning(
            f"Best-effort missing-task enqueue skipped for song {getattr(song, 'song_id', '?')}: {exc}"
        )
        return []


@router.get(
    "/api/song/{song_id}/metadata",
    status_code=status.HTTP_200_OK,
    response_class=JSONResponse,
)
def get_song_metadata(song_id: str, request: Request):
    """
    -------------------------------------------------------
    Retrieve normalized metadata for a specific song.
    -------------------------------------------------------
    Parameters:
       song_id - ID of the song to retrieve (str)
    Returns:
      metadata - dictionary containing song metadata (dict)
    -------------------------------------------------------
    """
    del request
    try:
        parsed_id = normalize_uuid(song_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid song ID"
        )

    try:
        logger.info(f"Fetching metadata for song with ID: {parsed_id}")
        res = get_song(song_id=parsed_id)
        if res is None:
            logger.error(f"Song with ID {parsed_id} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Song not found"
            )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error occurred while fetching song metadata: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching song metadata",
        )

    _best_effort_enqueue_missing(res)
    meta = _meta_to_dict(res.meta)
    meta["lyrics"] = normalize_lyrics(meta.get("lyrics"))
    meta["cover_art"] = _rewrite_cover_art(res.song_id, meta.get("cover_art"))
    return meta


@router.get(
    "/api/songs/{song_id}/cover",
    status_code=status.HTTP_200_OK,
)
def get_song_cover(song_id: str):
    """
    -------------------------------------------------------
    Serve internal Garage S3 cover art (or redirect external cover URLs).
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (str)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    try:
        parsed_id = normalize_uuid(song_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid song ID"
        )

    try:
        song = get_song(song_id=parsed_id)
        if song is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Song not found"
            )
        meta = _meta_to_dict(song.meta)
        cover_art = meta.get("cover_art")
        if not cover_art or not isinstance(cover_art, str):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Cover art not found"
            )
        if cover_art.startswith(("http://", "https://")):
            return RedirectResponse(url=cover_art, status_code=status.HTTP_302_FOUND)

        result = get_object_bytes(cover_art)
        if result is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Cover art not found"
            )
        content, media_type = result
        return Response(
            content=content,
            media_type=media_type,
            headers={"Cache-Control": "public, max-age=86400"},
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error occurred while fetching cover art for {parsed_id}: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching cover art",
        )


@router.get(
    "/api/stream/{song_id}",
    status_code=status.HTTP_200_OK,
)
def get_song_file(
    song_id: str,
    request: Request,
    user_id: str = Depends(require_auth),
):
    """
    -------------------------------------------------------
    Stream a song from Garage S3 with HTTP 206 Range support
    for any authenticated Clerk user.
    -------------------------------------------------------
    """
    try:
        parsed_id = normalize_uuid(song_id)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid song ID"
        )

    range_header = request.headers.get("range")
    try:
        stream = get_song_audio_stream(parsed_id, range_header=range_header)
        if stream is None:
            logger.error(f"Song with ID {parsed_id} not found")
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Song Audio file not found",
            )
    except InvalidRangeError as exc:
        raise HTTPException(
            status_code=status.HTTP_416_RANGE_NOT_SATISFIABLE,
            detail=str(exc),
            headers={"Accept-Ranges": "bytes"},
        )
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(f"Error occurred while fetching song: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching song",
        )

    if stream.start == 0:
        user_uuid = getattr(request.state, "user_uuid", None) or normalize_user_id(
            user_id
        )
        track_user_listen(
            user_id=user_uuid,
            user_name=getattr(request.state, "user_name", ""),
            user_full_name=getattr(request.state, "full_name", ""),
            target_id=parsed_id,
            target_type=LikeType.SONG,
        )
        try:
            song = get_song(song_id=parsed_id)
            if song is not None:
                _best_effort_enqueue_missing(song)
        except Exception as exc:
            logger.warning(
                f"Best-effort song lookup for enqueue skipped on {parsed_id}: {exc}"
            )

    headers = {
        "Accept-Ranges": "bytes",
        "Content-Length": str(stream.content_length),
        "Content-Disposition": f'inline; filename="{stream.filename}"',
        "Cache-Control": "private, max-age=31536000",
    }
    if stream.is_partial:
        headers["Content-Range"] = (
            f"bytes {stream.start}-{stream.end}/{stream.total_size}"
        )

    return StreamingResponse(
        stream.chunks,
        status_code=(
            status.HTTP_206_PARTIAL_CONTENT
            if stream.is_partial
            else status.HTTP_200_OK
        ),
        media_type=stream.media_type,
        headers=headers,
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
        return [
            {
                **row,
                "cover_art": _rewrite_cover_art(
                    row.get("song_id"), row.get("cover_art")
                ),
            }
            for row in songs_index
        ]
    except Exception as exc:
        logger.error(f"Error occurred while fetching songs index: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching songs index",
        )


def serialize_song_for_response(song: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Serialize a Song model or row dict with rewritten cover URL and normalized lyrics.
    -------------------------------------------------------
    Parameters:
       song - song model instance (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    if isinstance(song, dict):
        data = dict(song)
        song_id = data.get("song_id")
        meta = _meta_to_dict(data.get("meta"))
        if "cover_art" in meta:
            meta["cover_art"] = _rewrite_cover_art(song_id, meta.get("cover_art"))
        if meta.get("lyrics"):
            meta["lyrics"] = normalize_lyrics(meta.get("lyrics"))
        data["meta"] = meta
        return data

    meta = _meta_to_dict(song.meta)
    meta["cover_art"] = _rewrite_cover_art(song.song_id, meta.get("cover_art"))
    if meta.get("lyrics"):
        meta["lyrics"] = normalize_lyrics(meta.get("lyrics"))
    return {
        "song_id": str(song.song_id),
        "title": song.title,
        "artist_ids": [str(aid) for aid in (song.artist_ids or [])],
        "meta": meta,
        "created_at": song.created_at,
        "updated_at": song.updated_at,
    }


def _format_generated_song(row: dict[str, Any]) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Copy a generated song row, rewrite cover art URIs, and normalize lyrics.
    -------------------------------------------------------
    Parameters:
       row - database row dictionary (dict[str, Any])
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    return serialize_song_for_response(row)


# Constants
DEFAULT_MAX_GENERATED_SONGS_PER_USER = 20
_ACTIVE_GEN_STATUSES = {"pending", "processing"}


def _max_generated_songs_per_user() -> int:
    """
    -------------------------------------------------------
    Return the per-user cap on AI-generated tracks from the
    MAX_GENERATED_SONGS_PER_USER environment variable.
    -------------------------------------------------------
    Returns:
       limit - maximum AI-generated tracks allowed per user (int >= 1)
    -------------------------------------------------------
    """
    raw = os.getenv("MAX_GENERATED_SONGS_PER_USER", str(DEFAULT_MAX_GENERATED_SONGS_PER_USER))
    try:
        return max(1, int(raw))
    except ValueError:
        return DEFAULT_MAX_GENERATED_SONGS_PER_USER


def _count_active_jobs(jobs: list[Any]) -> int:
    """
    -------------------------------------------------------
    Count pending or processing generation jobs for quota checks.
    Failed jobs do not consume a user's generation quota.
    -------------------------------------------------------
    Parameters:
       jobs - list of generation job dicts or objects (list[Any])
    Returns:
       count - number of active pending/processing jobs (int >= 0)
    -------------------------------------------------------
    """
    count = 0
    for job in jobs:
        raw_status = job.get("status") if isinstance(job, dict) else getattr(job, "status", None)
        status_val = raw_status.value if hasattr(raw_status, "value") else raw_status
        if str(status_val or "").lower() in _ACTIVE_GEN_STATUSES:
            count += 1
    return count


def _user_generation_usage(user_id: str) -> tuple[int, int]:
    """
    -------------------------------------------------------
    Compute a user's current AI generation usage across completed
    tracks and active queued/processing jobs.
    -------------------------------------------------------
    Parameters:
       user_id - authenticated Clerk user identifier (str)
    Returns:
       usage - tuple of (used_count, max_limit) (tuple[int, int])
    -------------------------------------------------------
    """
    limit = _max_generated_songs_per_user()
    songs = get_generated_songs_for_user(user_id) or []
    try:
        jobs = list_user_generation_jobs(user_id) or []
    except Exception as exc:
        logger.warning(f"Unable to load generation jobs for quota check ({user_id}): {exc}")
        jobs = []
    return len(songs) + _count_active_jobs(jobs), limit


@router.post(
    "/api/songs/generate",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=GenerateSongResponse,
)
def generate_song(
    body: GenerateSongRequest,
    user_id: str = Depends(require_auth),
):
    """
    -------------------------------------------------------
    Enqueue an on-demand AI song generation job for the signed-in user
    after verifying the per-user generation cap.
    -------------------------------------------------------
    Parameters:
       body - mood prompt and optional target duration (GenerateSongRequest)
       user_id - authenticated user identifier from Clerk (str)
    Returns:
       response - queued job metadata (GenerateSongResponse)
    -------------------------------------------------------
    """
    try:
        used, limit = _user_generation_usage(user_id)
    except Exception as exc:
        logger.warning(f"Skipping generation cap lookup due to DB error for {user_id}: {exc}")
        used, limit = 0, _max_generated_songs_per_user()

    if used >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=(
                f"Generation limit reached ({used}/{limit} tracks). "
                "You can have up to 20 AI-generated tracks per account."
                if limit == DEFAULT_MAX_GENERATED_SONGS_PER_USER
                else f"Generation limit reached ({used}/{limit} tracks)."
            ),
        )

    try:
        result = enqueue_song_generation(
            user_id=user_id,
            mood=body.mood,
            duration_seconds=body.duration_seconds,
        )
    except Exception as exc:
        logger.error(f"Failed to enqueue song generation for user {user_id}: {exc}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Song generation queue is unavailable",
        )

    if result is None or getattr(result, "job", None) is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Song generation queue is unavailable",
        )

    job = result.job
    raw_status = getattr(job, "status", None) or "pending"
    status_val = raw_status.value if hasattr(raw_status, "value") else raw_status
    raw_created_at = getattr(job, "created_at", None)
    created_at = (
        raw_created_at.isoformat()
        if hasattr(raw_created_at, "isoformat")
        else (str(raw_created_at) if raw_created_at is not None else None)
    )
    return GenerateSongResponse(
        job_id=str(job.job_id),
        status=str(status_val),
        mood=body.mood,
        duration_seconds=body.duration_seconds,
        created_at=created_at,
    )


@router.get(
    "/api/songs/generated",
    status_code=status.HTTP_200_OK,
    response_model=GeneratedFeedResponse,
)
def get_generated_songs(user_id: str = Depends(require_auth)):
    """
    -------------------------------------------------------
    Return the signed-in user's completed AI-generated tracks,
    active/failed generation jobs, and remaining generation quota.
    -------------------------------------------------------
    Parameters:
       user_id - authenticated user identifier from Clerk (str)
    Returns:
       feed - user's generated songs, jobs, limit, and remaining quota (GeneratedFeedResponse)
    -------------------------------------------------------
    """
    try:
        rows = get_generated_songs_for_user(user_id)
    except Exception as exc:
        logger.error(f"Error fetching generated songs for user {user_id}: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching generated songs",
        )

    songs = [_format_generated_song(row) for row in rows]
    try:
        jobs = list_user_generation_jobs(user_id) or []
    except Exception as exc:
        logger.warning(f"Unable to load generation jobs for user {user_id}: {exc}")
        jobs = []

    limit = _max_generated_songs_per_user()
    used = len(songs) + _count_active_jobs(jobs)
    return GeneratedFeedResponse(
        songs=songs,
        jobs=jobs,
        limit=limit,
        remaining=max(0, limit - used),
    )
