"""
-------------------------------------------------------
Granular Sniffle queue task constants, missing-enrichment detector, and helpers
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from __future__ import annotations

from typing import Any, Optional
from uuid import UUID

from app.queue.client import get_queue_client
from app.utils.logger import get_logger

# Constants
logger = get_logger(__name__, "info")

APP_NAME = "automatic_sniffle"

TASK_GET_EMBEDDING = "get_embedding"
TASK_GET_GENRE = "get_genre"
TASK_GET_LYRICS = "get_lyrics"
TASK_GET_AUDIO_FEATURES = "get_audio_features"
TASK_GENERATE_SONG = "generate_song"
TASK_GENERATE_COVER_ART = "generate_cover_art"

ALL_SNIFFLE_TASKS: tuple[str, ...] = (
    TASK_GET_EMBEDDING,
    TASK_GET_GENRE,
    TASK_GET_LYRICS,
    TASK_GET_AUDIO_FEATURES,
    TASK_GENERATE_SONG,
    TASK_GENERATE_COVER_ART,
)

TASK_PRIORITIES: dict[str, int] = {
    TASK_GET_AUDIO_FEATURES: 15,
    TASK_GET_EMBEDDING: 10,
    TASK_GET_GENRE: 10,
    TASK_GET_LYRICS: 10,
    TASK_GENERATE_COVER_ART: 25,
    TASK_GENERATE_SONG: 50,
}

_USER_JOB_STATUSES = ("pending", "processing", "failed")
_ACTIVE_JOB_STATUSES = ("pending", "processing")
MAX_LIST_JOB_PAGES = 10


def _meta_to_dict(song_meta: Any) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Normalize a SongMetadata model, dict, or None into a plain dictionary.
    -------------------------------------------------------
    Parameters:
       song_meta - song metadata model or dictionary (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    if song_meta is None:
        return {}
    if isinstance(song_meta, dict):
        return song_meta
    if hasattr(song_meta, "model_dump"):
        return song_meta.model_dump()
    return dict(song_meta)


def _has_valid_embedding(embedding_vector: Optional[list[float]]) -> bool:
    """
    -------------------------------------------------------
    Return True if an embedding vector is present, non-empty, and non-zero.
    -------------------------------------------------------
    Parameters:
       embedding_vector - audio embedding vector (Optional[list[float]])
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    return (
        embedding_vector is not None
        and len(embedding_vector) > 0
        and any(v != 0 for v in embedding_vector)
    )


def _has_valid_genres(genres: Any) -> bool:
    """
    -------------------------------------------------------
    Return True if at least one non-empty genre string is present.
    -------------------------------------------------------
    Parameters:
       genres - list of genre labels (Any)
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    if not genres or not isinstance(genres, (list, tuple, set)):
        return False
    return any(isinstance(g, str) and g.strip() for g in genres)


def _has_valid_lyrics(lyrics: Any) -> bool:
    """
    -------------------------------------------------------
    Return True if non-empty lyrics text or timestamped chunks are present.
    -------------------------------------------------------
    Parameters:
       lyrics - lyrics text or structured dictionary (Any)
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    if not lyrics:
        return False
    if isinstance(lyrics, str):
        return bool(lyrics.strip())
    if isinstance(lyrics, dict):
        text = lyrics.get("text")
        if isinstance(text, str) and text.strip():
            return True
        chunks = lyrics.get("chunks") or lyrics.get("timestamped") or []
        return any(
            isinstance(chunk, dict) and str(chunk.get("text") or "").strip()
            for chunk in chunks
        )
    return False


def _has_valid_audio_features(meta: dict[str, Any]) -> bool:
    """
    -------------------------------------------------------
    Return True when bpm, key, and sampling_rate are all populated.
    -------------------------------------------------------
    Parameters:
       meta - metadata model or dictionary (dict[str, Any])
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    bpm = meta.get("bpm") or 0
    key = meta.get("key") or ""
    sampling_rate = meta.get("sampling_rate") or 0
    return bpm > 0 and bool(str(key).strip()) and sampling_rate > 0


def _resolve_queue(queue: Any) -> Any:
    """
    -------------------------------------------------------
    Return the explicit queue or fall back to the lazy singleton client.
    -------------------------------------------------------
    Parameters:
       queue - homelab-queue client instance (Any)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    return queue if queue is not None else get_queue_client()


def detect_missing_tasks(
    song_meta: dict,
    embedding_vector: Optional[list[float]],
    *,
    is_ai_artist: bool = False,
) -> list[str]:
    """
    -------------------------------------------------------
    Identify which granular enrichment tasks are still missing for a song.

        Detects missing/all-zero embeddings, empty genres, missing lyrics (skipped
        when ``is_ai_artist=True`` since AI-generated instrumentals have no lyrics),
        and missing audio features (``bpm <= 0``, empty ``key``, or
        ``sampling_rate <= 0``).
    -------------------------------------------------------
    Parameters:
       song_meta - song metadata model or dictionary (dict)
       embedding_vector - audio embedding vector (Optional[list[float]])
       is_ai_artist - whether the song belongs to the Sniffle AI artist (bool)
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    meta = _meta_to_dict(song_meta)
    missing: list[str] = []

    if not _has_valid_embedding(embedding_vector):
        missing.append(TASK_GET_EMBEDDING)
    if not _has_valid_genres(meta.get("genres")):
        missing.append(TASK_GET_GENRE)
    if not is_ai_artist and not _has_valid_lyrics(meta.get("lyrics")):
        missing.append(TASK_GET_LYRICS)
    if not _has_valid_audio_features(meta):
        missing.append(TASK_GET_AUDIO_FEATURES)

    return missing


def enqueue_missing_tasks_for_song(
    song_id: UUID | str,
    song_meta: dict,
    embedding_vector: Optional[list[float]],
    *,
    is_ai_artist: bool = False,
    queue: Any = None,
) -> list[str]:
    """
    -------------------------------------------------------
    Detect missing enrichment fields for a song and enqueue one deduped job per task.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (UUID | str)
       song_meta - song metadata model or dictionary (dict)
       embedding_vector - audio embedding vector (Optional[list[float]])
       is_ai_artist - whether the song belongs to the Sniffle AI artist (bool)
       queue - homelab-queue client instance (Any)
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    missing = detect_missing_tasks(
        song_meta, embedding_vector, is_ai_artist=is_ai_artist
    )
    if not missing:
        return []

    client = _resolve_queue(queue)
    if client is None:
        logger.warning(f"Queue unavailable; skipping missing tasks for song {song_id}.")
        return []

    sid = str(song_id)
    for task in missing:
        client.enqueue(
            app_name=APP_NAME,
            task_type=task,
            payload={"song_id": sid},
            dedupe_key=f"{task}:{sid}",
            priority=TASK_PRIORITIES.get(task, 10),
        )
    return missing


def enqueue_specific_tasks(
    song_id: UUID | str,
    tasks: list[str],
    *,
    queue: Any = None,
    extra_payload: Optional[dict] = None,
) -> list[str]:
    """
    -------------------------------------------------------
    Force-enqueue explicit task types for a song without deduplication.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (UUID | str)
       tasks - explicit list of task names to enqueue (list[str])
       queue - homelab-queue client instance (Any)
       extra_payload - extra payload (Optional[dict])
    Returns:
       result - returned value (list[str])
    -------------------------------------------------------
    """
    for task in tasks:
        if task not in ALL_SNIFFLE_TASKS:
            raise ValueError(f"Unsupported Sniffle task type: {task}")

    if not tasks:
        return []

    client = _resolve_queue(queue)
    if client is None:
        logger.warning(f"Queue unavailable; skipping specific tasks for song {song_id}.")
        return []

    sid = str(song_id)
    base_payload: dict[str, Any] = {**(extra_payload or {}), "song_id": sid}
    enqueued: list[str] = []
    for task in tasks:
        client.enqueue(
            app_name=APP_NAME,
            task_type=task,
            payload=dict(base_payload),
            dedupe_key=None,
            priority=TASK_PRIORITIES.get(task, 10),
        )
        enqueued.append(task)
    return enqueued


def enqueue_song_generation(
    user_id: str,
    mood: str,
    duration_seconds: Optional[int] = None,
    *,
    queue: Any = None,
) -> Any:
    """
    -------------------------------------------------------
    Enqueue an on-demand AI song generation job at high priority.
    -------------------------------------------------------
    Parameters:
       user_id - authenticated user identifier (str)
       mood - user-supplied mood prompt for generation (str)
       duration_seconds - optional target audio duration in seconds (Optional[int])
       queue - homelab-queue client instance (Any)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    client = _resolve_queue(queue)
    if client is None:
        logger.warning("Queue unavailable; cannot enqueue song generation job.")
        return None

    payload: dict[str, Any] = {"user_id": user_id, "mood": mood}
    if duration_seconds is not None:
        payload["duration_seconds"] = duration_seconds

    return client.enqueue(
        app_name=APP_NAME,
        task_type=TASK_GENERATE_SONG,
        payload=payload,
        dedupe_key=None,
        priority=TASK_PRIORITIES[TASK_GENERATE_SONG],
        max_attempts=3,
    )


def enqueue_cover_art_generation(
    song_id: UUID | str,
    *,
    title: str,
    mood: str = "",
    queue: Any = None,
) -> Any:
    """
    -------------------------------------------------------
    Enqueue a deduped cover-art generation job for a song.
    -------------------------------------------------------
    Parameters:
       song_id - unique identifier of the target song (UUID | str)
       title - title (str)
       mood - user-supplied mood prompt for generation (str)
       queue - homelab-queue client instance (Any)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    client = _resolve_queue(queue)
    if client is None:
        logger.warning(
            f"Queue unavailable; cannot enqueue cover art generation for song {song_id}."
        )
        return None

    sid = str(song_id)
    return client.enqueue(
        app_name=APP_NAME,
        task_type=TASK_GENERATE_COVER_ART,
        payload={"song_id": sid, "title": title, "mood": mood},
        dedupe_key=f"{TASK_GENERATE_COVER_ART}:{sid}",
        priority=TASK_PRIORITIES[TASK_GENERATE_COVER_ART],
    )


def _list_jobs_paginated(
    client: Any,
    *,
    status: str,
    page_size: int,
    task_type: Optional[str] = None,
    max_pages: int = MAX_LIST_JOB_PAGES,
) -> list[Any]:
    """
    -------------------------------------------------------
    Fetch jobs across pages with ``offset`` up to a bounded ``max_pages`` cap.
    -------------------------------------------------------
    Parameters:
       client - client (Any)
       status - status (str)
       page_size - number of items per page (int)
       task_type - Sniffle queue task name (Optional[str])
       max_pages - maximum pagination pages to fetch (int)
    Returns:
       result - returned value (list[Any])
    -------------------------------------------------------
    """
    collected: list[Any] = []
    offset = 0
    for _ in range(max_pages):
        kwargs: dict[str, Any] = {
            "app_name": APP_NAME,
            "status": status,
            "limit": page_size,
            "offset": offset,
        }
        if task_type is not None:
            kwargs["task_type"] = task_type
        page = client.list_jobs(**kwargs) or []
        collected.extend(page)
        if len(page) < page_size:
            break
        offset += page_size
    return collected


def list_user_generation_jobs(user_id: str, *, queue: Any = None) -> list[dict]:
    """
    -------------------------------------------------------
    List pending, processing, and failed ``generate_song`` jobs for ``user_id``.
    -------------------------------------------------------
    Parameters:
       user_id - authenticated user identifier (str)
       queue - homelab-queue client instance (Any)
    Returns:
       result - returned value (list[dict])
    -------------------------------------------------------
    """
    client = _resolve_queue(queue)
    if client is None:
        return []

    results: list[dict] = []
    for status in _USER_JOB_STATUSES:
        jobs = _list_jobs_paginated(
            client,
            status=status,
            page_size=50,
            task_type=TASK_GENERATE_SONG,
        )
        for job in jobs:
            payload = job.payload or {}
            if payload.get("user_id") != user_id:
                continue
            status_val = (
                job.status.value if hasattr(job.status, "value") else job.status
            )
            results.append(
                {
                    "job_id": str(job.job_id),
                    "status": str(status_val),
                    "mood": payload.get("mood", ""),
                    "duration_seconds": payload.get("duration_seconds"),
                    "error": job.error,
                    "created_at": (
                        job.created_at.isoformat() if job.created_at else None
                    ),
                }
            )
    return results


def list_active_tasks_by_song(*, queue: Any = None) -> dict[str, list[str]]:
    """
    -------------------------------------------------------
    Group active (pending and processing) task types by ``song_id``.
    -------------------------------------------------------
    Parameters:
       queue - homelab-queue client instance (Any)
    Returns:
       result - returned value (dict[str, list[str]])
    -------------------------------------------------------
    """
    client = _resolve_queue(queue)
    if client is None:
        return {}

    grouped: dict[str, list[str]] = {}
    for status in _ACTIVE_JOB_STATUSES:
        jobs = _list_jobs_paginated(client, status=status, page_size=200)
        for job in jobs:
            payload = job.payload or {}
            song_id = payload.get("song_id")
            if song_id is None:
                continue
            sid = str(song_id)
            tasks = grouped.setdefault(sid, [])
            if job.task_type not in tasks:
                tasks.append(job.task_type)
    return grouped
