"""
-------------------------------------------------------
Capable-machine worker CLI runner backed by homelab_queue.QueueClient
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from __future__ import annotations

import argparse
import socket
import sys
import threading
import time
from typing import Any, Optional

from dotenv import load_dotenv

from app.db.repository.artist_repo import AI_ARTIST_USERNAME, get_artist
from app.db.repository.song_repo import get_all_songs_with_health
from app.queue.client import close_queue_client, get_queue_client
from app.queue.sniffle_tasks import (
    ALL_SNIFFLE_TASKS,
    APP_NAME,
    enqueue_missing_tasks_for_song,
)
from app.utils.logger import get_logger
from app.worker.handlers import handle_job

logger = get_logger(__name__, "info")


def parse_tasks_arg(raw_tasks: Optional[str]) -> Optional[list[str]]:
    """
    -------------------------------------------------------
    Parse and validate a comma-separated list of Sniffle task types.
    -------------------------------------------------------
    Parameters:
       raw_tasks - comma-separated task type string (Optional[str])
    Returns:
       result - returned value (Optional[list[str]])
    -------------------------------------------------------
    """
    if not raw_tasks or not raw_tasks.strip():
        return None

    selected: list[str] = []
    for part in raw_tasks.split(","):
        task = part.strip()
        if not task:
            continue
        if task not in ALL_SNIFFLE_TASKS:
            raise ValueError(
                f"Unsupported task '{task}'. Valid tasks: {', '.join(ALL_SNIFFLE_TASKS)}"
            )
        if task not in selected:
            selected.append(task)
    return selected or None


def _lease_heartbeat(
    queue: Any,
    job_id: Any,
    worker_id: str,
    lease_seconds: float,
    stop_event: threading.Event,
) -> None:
    """
    -------------------------------------------------------
    Extend a job lease periodically while a long-running handler executes.
    -------------------------------------------------------
    Parameters:
       queue - homelab-queue client instance (Any)
       job_id - unique identifier of the queue job (Any)
       worker_id - unique identifier of the worker claiming jobs (str)
       lease_seconds - job lease duration in seconds (float)
       stop_event - optional threading event to signal loop shutdown (threading.Event)
    -------------------------------------------------------
    """
    interval = max(float(lease_seconds) / 3.0, 1.0)
    while not stop_event.wait(interval):
        try:
            queue.heartbeat(
                job_id, worker_id=worker_id, lease_seconds=lease_seconds
            )
        except Exception as exc:
            logger.warning(f"Lease heartbeat failed for job {job_id}: {exc}")


def process_one(
    queue: Any,
    *,
    worker_id: str,
    task_types: Optional[list[str]] = None,
    lease_seconds: float = 600.0,
) -> bool:
    """
    -------------------------------------------------------
    Dequeue and process a single job from ``homelab-queue``; return False if empty.
    -------------------------------------------------------
    Parameters:
       queue - homelab-queue client instance (Any)
       worker_id - unique identifier of the worker claiming jobs (str)
       task_types - optional list of Sniffle task names to filter (Optional[list[str]])
       lease_seconds - job lease duration in seconds (float)
    Returns:
       result - returned value (bool)
    -------------------------------------------------------
    """
    job = queue.dequeue(
        worker_id,
        app_name=APP_NAME,
        task_types=task_types,
        lease_seconds=lease_seconds,
    )
    if job is None:
        return False

    stop_event = threading.Event()
    hb_thread: Optional[threading.Thread] = None
    if lease_seconds > 0:
        hb_thread = threading.Thread(
            target=_lease_heartbeat,
            args=(queue, job.job_id, worker_id, lease_seconds, stop_event),
            daemon=True,
        )
        hb_thread.start()

    result: Any = None
    error: Optional[Exception] = None
    try:
        result = handle_job(job)
    except Exception as exc:
        logger.exception(f"Job {job.job_id} ({job.task_type}) failed: {exc}")
        error = exc
    finally:
        stop_event.set()
        if hb_thread is not None:
            hb_thread.join(timeout=1.0)

    if error is not None:
        queue.fail(
            job.job_id,
            error=str(error) or type(error).__name__,
            worker_id=worker_id,
        )
    else:
        queue.complete(job.job_id, worker_id=worker_id, result=result)
    return True


def run_once(
    queue: Any,
    *,
    worker_id: str,
    task_types: Optional[list[str]] = None,
    lease_seconds: float = 600.0,
) -> int:
    """
    -------------------------------------------------------
    Process all currently available matching jobs once and return count attempted.
    -------------------------------------------------------
    Parameters:
       queue - homelab-queue client instance (Any)
       worker_id - unique identifier of the worker claiming jobs (str)
       task_types - optional list of Sniffle task names to filter (Optional[list[str]])
       lease_seconds - job lease duration in seconds (float)
    Returns:
       result - returned value (int)
    -------------------------------------------------------
    """
    processed = 0
    while process_one(
        queue,
        worker_id=worker_id,
        task_types=task_types,
        lease_seconds=lease_seconds,
    ):
        processed += 1
    return processed


def scan_missing(*, queue: Any = None) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Scan all catalog songs and enqueue missing per-task enrichment jobs.
    -------------------------------------------------------
    Parameters:
       queue - homelab-queue client instance (Any)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    rows = get_all_songs_with_health()
    try:
        ai_artist = get_artist(username=AI_ARTIST_USERNAME)
        ai_artist_id = ai_artist.person_id if ai_artist is not None else None
    except Exception as exc:
        logger.debug(f"Skipping AI artist lookup during scan: {exc}")
        ai_artist_id = None

    jobs_enqueued = 0
    by_task: dict[str, int] = {}

    for row in rows:
        meta = row.get("meta") or {}
        embedding = (
            row.get("embedding_vector")
            if "embedding_vector" in row
            else row.get("vector")
        )
        artist_ids = row.get("artist_ids") or []
        artist_names = row.get("artist_names") or []
        meta_user = (
            meta.get("generated_for_user_id")
            if isinstance(meta, dict)
            else getattr(meta, "generated_for_user_id", None)
        )
        is_ai = bool(
            row.get("ai_generated")
            or meta_user
            or (ai_artist_id is not None and ai_artist_id in artist_ids)
            or ("Sniffle AI" in artist_names)
        )
        enqueued = enqueue_missing_tasks_for_song(
            row["song_id"],
            meta,
            embedding,
            is_ai_artist=is_ai,
            queue=queue,
        )
        jobs_enqueued += len(enqueued)
        for task in enqueued:
            by_task[task] = by_task.get(task, 0) + 1

    return {
        "songs_scanned": len(rows),
        "jobs_enqueued": jobs_enqueued,
        "by_task": by_task,
    }


def poll_loop(
    queue: Any,
    *,
    worker_id: str,
    poll_seconds: float,
    task_types: Optional[list[str]] = None,
    lease_seconds: float = 600.0,
    stop_event: Optional[threading.Event] = None,
) -> None:
    """
    -------------------------------------------------------
    Continuously drain available jobs and sleep ``poll_seconds`` between cycles.
    -------------------------------------------------------
    Parameters:
       queue - homelab-queue client instance (Any)
       worker_id - unique identifier of the worker claiming jobs (str)
       poll_seconds - delay in seconds between queue polling cycles (float)
       task_types - optional list of Sniffle task names to filter (Optional[list[str]])
       lease_seconds - job lease duration in seconds (float)
       stop_event - optional threading event to signal loop shutdown (Optional[threading.Event])
    -------------------------------------------------------
    """
    while True:
        try:
            run_once(
                queue,
                worker_id=worker_id,
                task_types=task_types,
                lease_seconds=lease_seconds,
            )
        except Exception as exc:
            logger.exception(
                f"Worker poll cycle failed; retrying after {poll_seconds}s: {exc}"
            )
        if stop_event is not None:
            if stop_event.wait(poll_seconds):
                break
        else:
            time.sleep(poll_seconds)


def build_parser() -> argparse.ArgumentParser:
    """
    -------------------------------------------------------
    Build the CLI argument parser for the capable-machine worker.
    -------------------------------------------------------
    Returns:
       result - returned value (argparse.ArgumentParser)
    -------------------------------------------------------
    """
    parser = argparse.ArgumentParser(
        description="Automatic Sniffle capable-machine homelab-queue worker"
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Process all currently queued matching jobs and exit",
    )
    parser.add_argument(
        "--poll",
        type=float,
        metavar="SECONDS",
        help="Poll the queue every SECONDS seconds",
    )
    parser.add_argument(
        "--tasks",
        type=str,
        default=None,
        help="Comma-separated list of task types to process",
    )
    parser.add_argument(
        "--scan-missing",
        action="store_true",
        help="Scan the catalog for missing enrichments and enqueue missing tasks",
    )
    parser.add_argument(
        "--worker-id",
        type=str,
        default=socket.gethostname(),
        help="Worker identifier reported to homelab-queue (default: hostname)",
    )
    parser.add_argument(
        "--lease-seconds",
        type=float,
        default=600.0,
        help="Lease duration in seconds for dequeued jobs (default: 600)",
    )
    return parser


def main(argv: Optional[list[str]] = None) -> int:
    """
    -------------------------------------------------------
    CLI entrypoint for running missing-task scans and worker loops.
    -------------------------------------------------------
    Parameters:
       argv - optional CLI argument list (Optional[list[str]])
    Returns:
       result - returned value (int)
    -------------------------------------------------------
    """
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.once and args.poll is not None:
        parser.error("--once and --poll cannot be used together")
    if args.poll is not None and args.poll <= 0:
        parser.error("--poll must be greater than 0")
    if args.lease_seconds <= 0:
        parser.error("--lease-seconds must be greater than 0")

    try:
        task_types = parse_tasks_arg(args.tasks)
    except ValueError as exc:
        parser.error(str(exc))

    queue = get_queue_client()
    if queue is None:
        logger.error(
            "Unable to connect to homelab-queue; check HOMELAB_QUEUE_DSN or RELDB_* env vars."
        )
        return 1

    try:
        if args.scan_missing:
            summary = scan_missing(queue=queue)
            logger.info(
                f"Scan complete: scanned={summary['songs_scanned']}, "
                f"enqueued={summary['jobs_enqueued']}, by_task={summary['by_task']}"
            )

        if args.poll is not None:
            try:
                poll_loop(
                    queue,
                    worker_id=args.worker_id,
                    poll_seconds=args.poll,
                    task_types=task_types,
                    lease_seconds=args.lease_seconds,
                )
            except KeyboardInterrupt:
                logger.info("Worker interrupted; shutting down.")
        elif args.once or not args.scan_missing:
            processed = run_once(
                queue,
                worker_id=args.worker_id,
                task_types=task_types,
                lease_seconds=args.lease_seconds,
            )
            logger.info(f"Worker run complete: processed={processed}")
    finally:
        close_queue_client()

    return 0


if __name__ == "__main__":
    sys.exit(main())
