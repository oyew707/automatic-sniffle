"""
-------------------------------------------------------
Public exports for Automatic Sniffle's homelab-queue integration
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from app.queue.client import build_queue_dsn, close_queue_client, get_queue_client
from app.queue.sniffle_tasks import (
    ALL_SNIFFLE_TASKS,
    APP_NAME,
    SniffleTask,
    TASK_GENERATE_COVER_ART,
    TASK_GENERATE_SONG,
    TASK_GET_AUDIO_FEATURES,
    TASK_GET_EMBEDDING,
    TASK_GET_GENRE,
    TASK_GET_LYRICS,
    TASK_PRIORITIES,
    detect_missing_tasks,
    enqueue_cover_art_generation,
    enqueue_missing_tasks_for_song,
    enqueue_song_generation,
    enqueue_specific_tasks,
    list_active_tasks_by_song,
    list_user_generation_jobs,
)

__all__ = [
    "ALL_SNIFFLE_TASKS",
    "APP_NAME",
    "SniffleTask",
    "TASK_GENERATE_COVER_ART",
    "TASK_GENERATE_SONG",
    "TASK_GET_AUDIO_FEATURES",
    "TASK_GET_EMBEDDING",
    "TASK_GET_GENRE",
    "TASK_GET_LYRICS",
    "TASK_PRIORITIES",
    "build_queue_dsn",
    "close_queue_client",
    "detect_missing_tasks",
    "enqueue_cover_art_generation",
    "enqueue_missing_tasks_for_song",
    "enqueue_song_generation",
    "enqueue_specific_tasks",
    "get_queue_client",
    "list_active_tasks_by_song",
    "list_user_generation_jobs",
]
