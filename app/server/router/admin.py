"""
-------------------------------------------------------
API Router for Admin song upload & catalog management endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

from __future__ import annotations

import posixpath
from typing import Any, Optional
from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    Body,
    Depends,
    File,
    Form,
    HTTPException,
    Request,
    UploadFile,
    status,
)
from fastapi.responses import JSONResponse

from app.db.repository.artist_repo import AI_ARTIST_USERNAME, get_artist, insert_artist
from app.db.repository.base_db import normalize_uuid
from app.db.repository.playlist_repo import get_playlist, insert_album
from app.db.repository.song_repo import (
    delete_song,
    get_all_songs_with_health,
    get_song,
    get_song_embedding,
    insert_song,
    update_song,
)
from app.db.repository.storage import delete_object, guess_media_type, upload_object
from app.db.schema import Artist, Playlist, Song, SongMetadata, meta_to_dict, normalize_lyrics
from app.queue.sniffle_tasks import (
    TASK_GET_AUDIO_FEATURES,
    TASK_GET_EMBEDDING,
    TASK_GET_GENRE,
    TASK_GET_LYRICS,
    _has_valid_lyrics,
    detect_missing_tasks,
    enqueue_missing_tasks_for_song,
    enqueue_specific_tasks,
    list_active_tasks_by_song,
)
from app.server.router.songs import (
    _rewrite_cover_art,
    serialize_song_for_response,
)
from app.server.schema import AdminRequeueRequest, AdminUpdateSongRequest
from app.server.security import require_admin
from app.utils.audio_tags import extract_audio_metadata, normalize_release_date
from app.utils.logger import get_logger

logger = get_logger(__name__, "info")
router = APIRouter()

ALLOWED_AUDIO_EXTENSIONS: frozenset[str] = frozenset({".flac", ".mp3", ".wav", ".m4a"})
ALLOWED_COVER_EXTENSIONS: frozenset[str] = frozenset({".jpg", ".jpeg", ".png", ".webp"})


def _parse_song_uuid(song_id: str) -> UUID:
    """
    -------------------------------------------------------
    Validate and parse a song_id path parameter into a UUID (400 on failure).
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (str)
    Returns:
       result - returned value (UUID)
    -------------------------------------------------------
    """
    try:
        return normalize_uuid(song_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid song ID",
        ) from exc


def _parse_csv(raw: Optional[str]) -> list[str]:
    """
    -------------------------------------------------------
    Split a comma-separated form string into stripped non-empty items.
    -------------------------------------------------------
    Parameters:
       raw - raw input value to normalize (Optional[str])
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    if not raw:
        return []
    return [part.strip() for part in raw.split(",") if part.strip()]


def _parse_optional_bool(raw: Optional[str]) -> Optional[bool]:
    """
    -------------------------------------------------------
    Parse an optional form boolean string without coercing omitted values to False.
    -------------------------------------------------------
    Parameters:
       raw - raw input value to normalize (Optional[str])
    Returns:
       result - returned value (Optional[bool])
    -------------------------------------------------------
    """
    if raw is None:
        return None
    cleaned = raw.strip().lower()
    if not cleaned:
        return None
    if cleaned in {"true", "1", "yes", "on"}:
        return True
    if cleaned in {"false", "0", "no", "off"}:
        return False
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail=f"Invalid boolean value: {raw}",
    )


def _get_or_create_artists(artist_names: list[str]) -> list[UUID]:
    """
    -------------------------------------------------------
    Look up or create Artist rows by name/username, preserving order.
    -------------------------------------------------------
    Parameters:
       artist_names - artist names (list[str])
    Returns:
       result - returned value (list[UUID])
    -------------------------------------------------------
    """
    artist_ids: list[UUID] = []
    seen_names: set[str] = set()
    for raw_name in artist_names:
        name = raw_name.strip()
        if not name or name in seen_names:
            continue
        seen_names.add(name)
        artist = get_artist(username=name)
        if artist is None:
            artist = insert_artist(
                Artist(
                    person_id=uuid4(),
                    username=name,
                    name=name,
                    is_band=False,
                )
            )
        if artist is not None:
            artist_ids.append(artist.person_id)
    return artist_ids


def _get_or_create_album(
    album_name: Optional[str], artist_ids: list[UUID]
) -> Optional[Playlist]:
    """
    -------------------------------------------------------
    Look up or create an album Playlist row by name.
    -------------------------------------------------------
    Parameters:
       album_name - album name (Optional[str])
       artist_ids - artist ids (list[UUID])
    Returns:
       result - returned value (Optional[Playlist])
    -------------------------------------------------------
    """
    if not album_name or not album_name.strip():
        return None
    clean_name = album_name.strip()
    album = get_playlist(name=clean_name)
    if album is None:
        album = insert_album(
            Playlist(
                playlist_id=uuid4(),
                name=clean_name,
                description=None,
                user_ids=[str(aid) for aid in artist_ids],
                is_album=True,
                public=True,
            )
        )
    return album


def _safe_get_ai_artist_id() -> Optional[UUID]:
    """
    -------------------------------------------------------
    Best-effort lookup of the dedicated Sniffle AI artist UUID.
    -------------------------------------------------------
    Returns:
       result - returned value (Optional[UUID])
    -------------------------------------------------------
    """
    try:
        artist = get_artist(username=AI_ARTIST_USERNAME)
        return artist.person_id if artist is not None else None
    except Exception as exc:
        logger.debug(f"Skipping AI artist lookup: {exc}")
        return None


def _is_ai_song(
    *,
    artist_ids: list[Any],
    meta: dict[str, Any],
    ai_artist_id: Optional[UUID],
    artist_names: Optional[list[str]] = None,
    row_flag: Optional[bool] = None,
) -> bool:
    """
    -------------------------------------------------------
    Determine whether a song belongs to the Sniffle AI catalog.
    -------------------------------------------------------
    Parameters:
       artist_ids - artist ids (list[Any])
       meta - metadata model or dictionary (dict[str, Any])
       ai_artist_id - ai artist id (Optional[UUID])
       artist_names - artist names (Optional[list[str]])
       row_flag - row flag (Optional[bool])
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    if row_flag:
        return True
    if meta.get("generated_for_user_id"):
        return True
    if ai_artist_id is not None and ai_artist_id in (artist_ids or []):
        return True
    return bool(artist_names and "Sniffle AI" in artist_names)


def _serialize_song(song: Song) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Serialize a Song model with rewritten cover URL and normalized lyrics.
    -------------------------------------------------------
    Parameters:
       song - song model instance (Song)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    return serialize_song_for_response(song)


def _safe_delete_s3_keys(keys: list[str]) -> tuple[list[str], list[str]]:
    """
    -------------------------------------------------------
    Best-effort deletion of S3 objects, returning (deleted_keys, warnings).
    -------------------------------------------------------
    Parameters:
       keys - keys (list[str])
    Returns:
       result - returned value (tuple[list[str], list[str]])
    -------------------------------------------------------
    """
    deleted_keys: list[str] = []
    warnings: list[str] = []
    for key in keys:
        try:
            if delete_object(key):
                deleted_keys.append(key)
        except Exception as exc:
            logger.warning(f"Failed to clean up S3 object {key}: {exc}")
            warnings.append(f"{key}: {exc}")
    return deleted_keys, warnings


def _safe_enqueue_missing(song: Song, meta_dict: dict[str, Any]) -> list[str]:
    """
    -------------------------------------------------------
    Best-effort enqueue of missing enrichment tasks for a newly ingested song.
    -------------------------------------------------------
    Parameters:
       song - song model instance (Song)
       meta_dict - meta dict (dict[str, Any])
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    try:
        artist_ids = song.artist_ids or []
        ai_artist_id = (
            _safe_get_ai_artist_id()
            if artist_ids or meta_dict.get("generated_for_user_id")
            else None
        )
        is_ai = _is_ai_song(
            artist_ids=artist_ids,
            meta=meta_dict,
            ai_artist_id=ai_artist_id,
        )
        return enqueue_missing_tasks_for_song(
            song.song_id,
            song.meta,
            None,
            is_ai_artist=is_ai,
        )
    except Exception as exc:
        logger.warning(
            f"Best-effort enqueue skipped after upload for song {song.song_id}: {exc}"
        )
        return []


def _ingest_uploaded_song(
    *,
    filename: str,
    audio_bytes: bytes,
    info_bytes: Optional[bytes] = None,
    cover_bytes: Optional[bytes] = None,
    cover_ext: Optional[str] = None,
    title_override: Optional[str] = None,
    artists_override: Optional[list[str]] = None,
    album_override: Optional[str] = None,
    release_date_override: Optional[str] = None,
    explicit_override: Optional[bool] = None,
    genres_override: Optional[list[str]] = None,
    description_override: Optional[str] = None,
) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Validate, extract tags, upload audio/cover to S3, persist to DB, and enqueue tasks.
    -------------------------------------------------------
    Parameters:
       filename - original filename with extension (str)
       audio_bytes - raw audio file bytes (bytes)
       info_bytes - raw .info.json file bytes (Optional[bytes])
       cover_bytes - cover bytes (Optional[bytes])
       cover_ext - cover ext (Optional[str])
       title_override - title override (Optional[str])
       artists_override - artists override (Optional[list[str]])
       album_override - album override (Optional[str])
       release_date_override - release date override (Optional[str])
       explicit_override - explicit override (Optional[bool])
       genres_override - genres override (Optional[list[str]])
       description_override - description override (Optional[str])
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    base_name = posixpath.basename((filename or "").replace("\\", "/"))
    ext = posixpath.splitext(base_name)[1].lower()
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise ValueError(f"Unsupported audio file extension: {ext or 'none'}")
    if not audio_bytes:
        raise ValueError("Audio file is empty")

    tags = extract_audio_metadata(base_name, audio_bytes, info_bytes)

    final_title = (
        title_override.strip()
        if title_override and title_override.strip()
        else tags.title
    )
    final_artists = artists_override if artists_override else tags.artists
    final_album = (
        album_override.strip()
        if album_override and album_override.strip()
        else tags.album
    )
    final_release_date = (
        normalize_release_date(release_date_override)
        if release_date_override and release_date_override.strip()
        else tags.release_date
    )
    final_explicit = (
        explicit_override if explicit_override is not None else tags.explicit
    )
    final_genres = genres_override if genres_override is not None else []
    final_description = (
        description_override.strip()
        if description_override and description_override.strip()
        else tags.description
    )

    resolved_cover_bytes = cover_bytes if cover_bytes else tags.cover_bytes
    resolved_cover_ext = (
        cover_ext.lower()
        if cover_bytes and cover_ext
        else (tags.cover_ext or ".jpg")
    )

    song_id = uuid4()
    object_key = f"{song_id}{ext}"
    uploaded_keys: list[str] = []

    upload_object(object_key, audio_bytes, content_type=guess_media_type(object_key))
    uploaded_keys.append(object_key)

    cover_art_value: Optional[str] = tags.cover_art_url
    if resolved_cover_bytes:
        cover_key = f"covers/{song_id}{resolved_cover_ext}"
        try:
            upload_object(
                cover_key,
                resolved_cover_bytes,
                content_type=guess_media_type(cover_key),
            )
            uploaded_keys.append(cover_key)
            cover_art_value = f"s3://{cover_key}"
        except Exception:
            _safe_delete_s3_keys(uploaded_keys)
            raise

    try:
        artist_ids = _get_or_create_artists(final_artists) if final_artists else []
        album_obj = (
            _get_or_create_album(final_album, artist_ids) if final_album else None
        )
        meta = SongMetadata(
            duration=tags.duration,
            release_date=final_release_date,
            explicit=final_explicit,
            bpm=0,
            key="",
            sampling_rate=tags.sampling_rate,
            album=str(album_obj.playlist_id) if album_obj is not None else None,
            genres=final_genres,
            cover_art=cover_art_value,
            lyrics=None,
            description=final_description,
            object_file=object_key,
        )
        song = Song(
            song_id=song_id,
            title=final_title,
            artist_ids=artist_ids,
            meta=meta,
        )
        saved_song = insert_song(song, audio_embedding=None)
        if saved_song is None:
            raise RuntimeError("Failed to insert song into database")
    except Exception:
        _safe_delete_s3_keys(uploaded_keys)
        raise

    enqueued_tasks = _safe_enqueue_missing(saved_song, meta_to_dict(saved_song.meta))
    return {
        "song": _serialize_song(saved_song),
        "enqueued_tasks": enqueued_tasks,
    }


def _split_upload_path(filename: str) -> tuple[str, str, str, str]:
    """
    -------------------------------------------------------
    Classify a batch upload path into (dir_lower, stem, ext_lower, kind).
    -------------------------------------------------------
    Parameters:
       filename - original filename with extension (str)
    Returns:
       result - returned value (tuple[str, str, str, str])
    -------------------------------------------------------
    """
    norm_path = (filename or "").replace("\\", "/").lstrip("./")
    dir_part = posixpath.dirname(norm_path).lower()
    base_name = posixpath.basename(norm_path)
    if base_name.lower().endswith(".info.json"):
        stem = base_name[: -len(".info.json")]
        return dir_part, stem, ".info.json", "info_json"

    stem, ext = posixpath.splitext(base_name)
    ext_lower = ext.lower()
    if ext_lower in ALLOWED_AUDIO_EXTENSIONS:
        kind = "audio"
    elif ext_lower in ALLOWED_COVER_EXTENSIONS:
        kind = "cover"
    else:
        kind = "unsupported"
    return dir_part, stem, ext_lower, kind


@router.get("/api/admin/me", status_code=status.HTTP_200_OK)
def admin_me(request: Request, user_id: str = Depends(require_admin)):
    """
    -------------------------------------------------------
    Return current admin session verification details for frontend navigation.
    -------------------------------------------------------
    Parameters:
       request - incoming FastAPI request object (Request)
       user_id - authenticated user identifier (str)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    return {
        "is_admin": True,
        "user_id": user_id,
        "user_name": getattr(request.state, "user_name", ""),
        "full_name": getattr(request.state, "full_name", ""),
    }


@router.get("/api/admin/songs", status_code=status.HTTP_200_OK, response_class=JSONResponse)
def list_admin_songs(_: str = Depends(require_admin)):
    """
    -------------------------------------------------------
    List all catalog songs with enrichment health flags and active queue tasks.
    -------------------------------------------------------
    Parameters:
       _ - input parameter (str)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    try:
        rows = get_all_songs_with_health()
    except Exception as exc:
        logger.error(f"Error fetching admin song health list: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error fetching songs catalog",
        )

    ai_artist_id = _safe_get_ai_artist_id()
    try:
        active_tasks_map = list_active_tasks_by_song() or {}
    except Exception as exc:
        logger.warning(f"Queue unavailable while listing admin songs: {exc}")
        active_tasks_map = {}

    results: list[dict[str, Any]] = []
    for row in rows:
        sid = row.get("song_id")
        sid_str = str(sid)
        meta = meta_to_dict(row.get("meta"))
        cover_art = _rewrite_cover_art(sid, meta.get("cover_art"))
        meta["cover_art"] = cover_art
        if meta.get("lyrics"):
            meta["lyrics"] = normalize_lyrics(meta.get("lyrics"))

        embedding = (
            row.get("embedding_vector")
            if "embedding_vector" in row
            else row.get("vector")
        )
        artist_ids = row.get("artist_ids") or []
        artist_names = row.get("artist_names") or []
        is_ai = _is_ai_song(
            artist_ids=artist_ids,
            meta=meta,
            ai_artist_id=ai_artist_id,
            artist_names=artist_names,
            row_flag=row.get("ai_generated"),
        )
        missing = detect_missing_tasks(meta, embedding, is_ai_artist=is_ai)

        results.append(
            {
                "song_id": sid_str,
                "title": row.get("title"),
                "artist_ids": [str(aid) for aid in artist_ids],
                "artist_names": list(artist_names),
                "cover_art": cover_art,
                "duration": meta.get("duration", 0),
                "release_date": meta.get("release_date", ""),
                "explicit": bool(meta.get("explicit", False)),
                "bpm": meta.get("bpm", 0),
                "key": meta.get("key", ""),
                "sampling_rate": meta.get("sampling_rate", 0),
                "album": meta.get("album"),
                "genres": meta.get("genres") or [],
                "description": meta.get("description"),
                "object_file": meta.get("object_file"),
                "ai_generated": is_ai,
                "has_embedding": TASK_GET_EMBEDDING not in missing,
                "has_genres": TASK_GET_GENRE not in missing,
                "has_lyrics": _has_valid_lyrics(meta.get("lyrics")),
                "has_audio_features": TASK_GET_AUDIO_FEATURES not in missing,
                "pending_tasks": active_tasks_map.get(sid_str, []),
                "meta": meta,
                "created_at": row.get("created_at"),
                "updated_at": row.get("updated_at"),
            }
        )
    return results


@router.post("/api/admin/songs", status_code=status.HTTP_201_CREATED)
async def upload_single_song(
    _: str = Depends(require_admin),
    audio_file: UploadFile = File(...),
    cover_file: Optional[UploadFile] = File(default=None),
    info_json: Optional[UploadFile] = File(default=None),
    title: Optional[str] = Form(default=None),
    artists: Optional[str] = Form(default=None),
    album: Optional[str] = Form(default=None),
    release_date: Optional[str] = Form(default=None),
    explicit: Optional[str] = Form(default=None),
    genres: Optional[str] = Form(default=None),
    description: Optional[str] = Form(default=None),
):
    """
    -------------------------------------------------------
    Upload a single audio track with optional cover, .info.json, and metadata overrides.
    -------------------------------------------------------
    Parameters:
       _ - input parameter (str)
       audio_file - audio file (UploadFile)
       cover_file - cover file (Optional[UploadFile])
       info_json - optional .info.json file upload (Optional[UploadFile])
       title - title (Optional[str])
       artists - artists (Optional[str])
       album - album (Optional[str])
       release_date - release date (Optional[str])
       explicit - explicit (Optional[str])
       genres - list of genre labels (Optional[str])
       description - description (Optional[str])
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    audio_bytes = await audio_file.read()
    info_bytes = await info_json.read() if info_json is not None else None

    cover_bytes: Optional[bytes] = None
    cover_ext: Optional[str] = None
    if cover_file is not None and (cover_file.filename or ""):
        raw_cover = await cover_file.read()
        if raw_cover:
            c_ext = posixpath.splitext(
                posixpath.basename(cover_file.filename.replace("\\", "/"))
            )[1].lower()
            if c_ext not in ALLOWED_COVER_EXTENSIONS:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported cover image extension: {c_ext or 'none'}",
                )
            cover_bytes = raw_cover
            cover_ext = c_ext

    explicit_override = _parse_optional_bool(explicit)
    artists_override = _parse_csv(artists) if artists and artists.strip() else None
    genres_override = _parse_csv(genres) if genres and genres.strip() else None

    try:
        return _ingest_uploaded_song(
            filename=audio_file.filename or "",
            audio_bytes=audio_bytes,
            info_bytes=info_bytes,
            cover_bytes=cover_bytes,
            cover_ext=cover_ext,
            title_override=title,
            artists_override=artists_override,
            album_override=album,
            release_date_override=release_date,
            explicit_override=explicit_override,
            genres_override=genres_override,
            description_override=description,
        )
    except ValueError as exc:
        logger.warning(
            f"Admin upload rejected (400) for {audio_file.filename}: {exc!r}",
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc) or repr(exc),
        ) from exc
    except HTTPException:
        raise
    except Exception as exc:
        logger.error(
            f"Error uploading single song {audio_file.filename}: {exc!r}",
            exc_info=True,
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload song: {exc}",
        ) from exc


@router.post("/api/admin/songs/batch", status_code=status.HTTP_201_CREATED)
async def upload_batch_songs(
    _: str = Depends(require_admin),
    files: list[UploadFile] = File(...),
):
    """
    -------------------------------------------------------
    Upload a batch/folder of audio files paired by stem with .info.json and covers.
    -------------------------------------------------------
    Parameters:
       _ - input parameter (str)
       files - list of uploaded files for batch ingestion (list[UploadFile])
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files provided",
        )

    info_by_dir_stem: dict[tuple[str, str], UploadFile] = {}
    info_by_stem: dict[str, UploadFile] = {}
    cover_by_dir_stem: dict[tuple[str, str], tuple[str, UploadFile]] = {}
    cover_by_stem: dict[str, tuple[str, UploadFile]] = {}
    audio_entries: list[tuple[str, str, UploadFile]] = []
    failed: list[dict[str, str]] = []

    for upload in files:
        fname = upload.filename or ""
        dir_part, stem, ext_lower, kind = _split_upload_path(fname)
        stem_key = stem.lower()
        if kind == "info_json":
            info_by_dir_stem[(dir_part, stem_key)] = upload
            info_by_stem.setdefault(stem_key, upload)
        elif kind == "cover":
            cover_by_dir_stem[(dir_part, stem_key)] = (ext_lower, upload)
            cover_by_stem.setdefault(stem_key, (ext_lower, upload))
        elif kind == "audio":
            audio_entries.append((dir_part, stem_key, upload))
        else:
            failed.append(
                {
                    "filename": fname,
                    "error": f"Unsupported file extension: {ext_lower or 'none'}",
                }
            )

    info_cache: dict[int, bytes] = {}
    cover_cache: dict[int, bytes] = {}
    stem_counts: dict[str, int] = {}
    for _, stem_key, _ in audio_entries:
        stem_counts[stem_key] = stem_counts.get(stem_key, 0) + 1
    succeeded: list[dict[str, Any]] = []

    for dir_part, stem_key, audio_upload in audio_entries:
        fname = audio_upload.filename or ""
        allow_stem_fallback = stem_counts.get(stem_key, 0) == 1
        try:
            audio_bytes = await audio_upload.read()

            info_upload = info_by_dir_stem.get((dir_part, stem_key))
            if info_upload is None and allow_stem_fallback:
                info_upload = info_by_stem.get(stem_key)
            info_bytes: Optional[bytes] = None
            if info_upload is not None:
                cache_key = id(info_upload)
                if cache_key not in info_cache:
                    info_cache[cache_key] = await info_upload.read()
                info_bytes = info_cache[cache_key]

            cover_entry = cover_by_dir_stem.get((dir_part, stem_key))
            if cover_entry is None and allow_stem_fallback:
                cover_entry = cover_by_stem.get(stem_key)
            cover_bytes: Optional[bytes] = None
            cover_ext: Optional[str] = None
            if cover_entry is not None:
                c_ext, cover_upload = cover_entry
                cache_key = id(cover_upload)
                if cache_key not in cover_cache:
                    cover_cache[cache_key] = await cover_upload.read()
                raw_cover = cover_cache[cache_key]
                if raw_cover:
                    cover_bytes = raw_cover
                    cover_ext = c_ext

            ingested = _ingest_uploaded_song(
                filename=fname,
                audio_bytes=audio_bytes,
                info_bytes=info_bytes,
                cover_bytes=cover_bytes,
                cover_ext=cover_ext,
            )
            succeeded.append(
                {
                    "filename": fname,
                    **ingested,
                }
            )
        except Exception as exc:
            logger.warning(f"Batch upload failed for {fname}: {exc}")
            failed.append({"filename": fname, "error": str(exc)})

    return {"succeeded": succeeded, "failed": failed}


@router.post("/api/admin/songs/scan-missing", status_code=status.HTTP_200_OK)
def scan_missing_tasks(_: str = Depends(require_admin)):
    """
    -------------------------------------------------------
    Scan all catalog songs and enqueue missing per-task enrichment jobs.
    -------------------------------------------------------
    Parameters:
       _ - input parameter (str)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    try:
        rows = get_all_songs_with_health()
    except Exception as exc:
        logger.error(f"Error scanning catalog for missing tasks: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to scan catalog",
        )

    ai_artist_id = _safe_get_ai_artist_id()
    jobs_enqueued = 0
    by_task: dict[str, int] = {}

    for row in rows:
        meta = meta_to_dict(row.get("meta"))
        embedding = (
            row.get("embedding_vector")
            if "embedding_vector" in row
            else row.get("vector")
        )
        is_ai = _is_ai_song(
            artist_ids=row.get("artist_ids") or [],
            meta=meta,
            ai_artist_id=ai_artist_id,
            artist_names=row.get("artist_names") or [],
            row_flag=row.get("ai_generated"),
        )
        try:
            enqueued = enqueue_missing_tasks_for_song(
                row["song_id"],
                meta,
                embedding,
                is_ai_artist=is_ai,
            )
        except Exception as exc:
            logger.error(
                f"Failed enqueuing missing tasks during scan for {row.get('song_id')}: {exc}"
            )
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Task queue is unavailable",
            ) from exc

        jobs_enqueued += len(enqueued)
        for task in enqueued:
            by_task[task] = by_task.get(task, 0) + 1

    return {
        "songs_scanned": len(rows),
        "jobs_enqueued": jobs_enqueued,
        "by_task": by_task,
    }


@router.patch("/api/admin/songs/{song_id}", status_code=status.HTTP_200_OK)
def patch_admin_song(
    song_id: str,
    payload: AdminUpdateSongRequest,
    _: str = Depends(require_admin),
):
    """
    -------------------------------------------------------
    Update song title, artist_ids, and/or JSONB metadata fields.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (str)
       payload - payload (AdminUpdateSongRequest)
       _ - input parameter (str)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    parsed_id = _parse_song_uuid(song_id)
    existing = get_song(song_id=parsed_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Song not found",
        )

    fields_set = payload.model_fields_set
    new_title: Optional[str] = None
    if "title" in fields_set and payload.title is not None:
        stripped = payload.title.strip()
        if not stripped:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Title cannot be empty",
            )
        new_title = stripped

    new_artist_ids: Optional[list[UUID]] = None
    if "artist_ids" in fields_set and payload.artist_ids is not None:
        new_artist_ids = payload.artist_ids
    elif "artists" in fields_set and payload.artists is not None:
        cleaned_artists = [a.strip() for a in payload.artists if a and a.strip()]
        if cleaned_artists:
            new_artist_ids = _get_or_create_artists(cleaned_artists)

    meta_updates: dict[str, Any] = {}
    if "genres" in fields_set:
        meta_updates["genres"] = [
            g.strip() for g in (payload.genres or []) if g and g.strip()
        ]
    for scalar_field in ("bpm", "duration", "sampling_rate", "explicit"):
        if scalar_field in fields_set:
            val = getattr(payload, scalar_field)
            if val is not None:
                meta_updates[scalar_field] = val
    if "key" in fields_set and payload.key is not None:
        meta_updates["key"] = payload.key.strip()
    if "release_date" in fields_set and payload.release_date is not None:
        meta_updates["release_date"] = normalize_release_date(payload.release_date)
    if "description" in fields_set:
        meta_updates["description"] = (
            payload.description.strip() if payload.description else None
        )
    if "cover_art" in fields_set:
        cleaned_cover = payload.cover_art.strip() if payload.cover_art else None
        existing_cover = meta_to_dict(existing.meta).get("cover_art")
        if not (
            cleaned_cover == f"/api/songs/{parsed_id}/cover"
            and isinstance(existing_cover, str)
            and existing_cover.startswith("s3://")
        ):
            meta_updates["cover_art"] = cleaned_cover
    if "lyrics" in fields_set:
        meta_updates["lyrics"] = (
            normalize_lyrics(payload.lyrics) if payload.lyrics else None
        )
    if "album" in fields_set:
        raw_album = payload.album.strip() if payload.album else ""
        if not raw_album:
            meta_updates["album"] = None
        else:
            try:
                meta_updates["album"] = str(UUID(raw_album))
            except ValueError:
                target_artists = (
                    new_artist_ids
                    if new_artist_ids is not None
                    else (existing.artist_ids or [])
                )
                album_obj = _get_or_create_album(raw_album, target_artists)
                meta_updates["album"] = (
                    str(album_obj.playlist_id) if album_obj is not None else None
                )

    updated = update_song(
        parsed_id,
        title=new_title,
        artist_ids=new_artist_ids,
        meta_updates=meta_updates or None,
    )
    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Song not found",
        )
    return _serialize_song(updated)


@router.delete("/api/admin/songs/{song_id}", status_code=status.HTTP_200_OK)
def delete_admin_song(song_id: str, _: str = Depends(require_admin)):
    """
    -------------------------------------------------------
    Delete a song from Postgres and clean up its audio and S3 cover art objects.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (str)
       _ - input parameter (str)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    parsed_id = _parse_song_uuid(song_id)
    deleted = delete_song(parsed_id)
    if deleted is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Song not found",
        )

    meta = meta_to_dict(deleted.meta)
    keys_to_delete: list[str] = []

    object_file = meta.get("object_file")
    if isinstance(object_file, str) and object_file.strip():
        keys_to_delete.append(object_file)

    cover_art = meta.get("cover_art")
    if isinstance(cover_art, str) and cover_art.startswith("s3://"):
        keys_to_delete.append(cover_art)

    deleted_s3_keys, s3_warnings = _safe_delete_s3_keys(keys_to_delete)

    return {
        "deleted": True,
        "song_id": str(deleted.song_id),
        "deleted_s3_keys": deleted_s3_keys,
        "s3_warnings": s3_warnings,
    }


@router.post("/api/admin/songs/{song_id}/requeue", status_code=status.HTTP_200_OK)
def requeue_song_tasks(
    song_id: str,
    body: Optional[AdminRequeueRequest] = Body(default=None),
    _: str = Depends(require_admin),
):
    """
    -------------------------------------------------------
    Force-enqueue specific tasks or detect and enqueue all missing tasks for a song.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (str)
       body - validated request body schema (Optional[AdminRequeueRequest])
       _ - input parameter (str)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    parsed_id = _parse_song_uuid(song_id)
    try:
        song = get_song(song_id=parsed_id)
    except Exception as exc:
        logger.error(f"Error fetching song {parsed_id} for requeue: {exc}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to fetch song",
        ) from exc
    if song is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Song not found",
        )

    meta = meta_to_dict(song.meta)
    if body is None or body.tasks is None:
        try:
            embedding = get_song_embedding(parsed_id)
            ai_artist_id = _safe_get_ai_artist_id()
            is_ai = _is_ai_song(
                artist_ids=song.artist_ids or [],
                meta=meta,
                ai_artist_id=ai_artist_id,
            )
            enqueued = enqueue_missing_tasks_for_song(
                parsed_id,
                song.meta,
                embedding,
                is_ai_artist=is_ai,
            )
        except Exception as exc:
            logger.error(f"Failed requeuing missing tasks for {parsed_id}: {exc}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Task queue is unavailable",
            ) from exc
    elif not body.tasks:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="tasks list cannot be empty",
        )
    else:
        mood = body.mood if body.mood is not None else (meta.get("generation_mood") or "")
        try:
            enqueued = enqueue_specific_tasks(
                parsed_id,
                body.tasks,
                extra_payload={"title": song.title, "mood": mood},
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc
        except Exception as exc:
            logger.error(f"Failed requeuing specific tasks for {parsed_id}: {exc}")
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Task queue is unavailable",
            ) from exc

    return {
        "song_id": str(parsed_id),
        "enqueued_tasks": enqueued,
    }
