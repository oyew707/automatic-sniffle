"""
-------------------------------------------------------
Lazy singleton client and DSN wiring for homelab-queue
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from __future__ import annotations

import os
import threading
from typing import Any, Optional
from urllib.parse import quote_plus

try:
    from homelab_queue import QueueClient
except ImportError:
    QueueClient = Any  # type: ignore[misc, assignment]

from app.utils.logger import get_logger

# Constants
logger = get_logger(__name__, "info")

DEFAULT_QUEUE_DB_NAME = "queue"
_client_lock = threading.Lock()
_queue_client: Optional["QueueClient"] = None


def build_queue_dsn() -> Optional[str]:
    """
    -------------------------------------------------------
    Build the PostgreSQL DSN for homelab-queue from environment variables.
    Prefers HOMELAB_QUEUE_DSN if set; otherwise builds from RELDB_* /
    POSTGRES_* credentials and QUEUE_DB_NAME.
    -------------------------------------------------------
    Returns:
       dsn - PostgreSQL connection URI, or None if unconfigured (Optional[str])
    -------------------------------------------------------
    """
    explicit_dsn = os.getenv("HOMELAB_QUEUE_DSN")
    if explicit_dsn:
        return explicit_dsn

    user = os.getenv("RELDB_USER") or os.getenv("POSTGRES_USERNAME")
    password = os.getenv("RELDB_PASS") or os.getenv("POSTGRES_PASSWORD")
    if not user or not password:
        return None

    host = os.getenv("RELDB_HOST") or "localhost"
    port = os.getenv("RELDB_PORT") or "5432"
    queue_db = os.getenv("QUEUE_DB_NAME") or DEFAULT_QUEUE_DB_NAME
    return f"postgresql://{quote_plus(user)}:{quote_plus(password)}@{host}:{port}/{queue_db}"


def get_queue_client() -> Optional["QueueClient"]:
    """
    -------------------------------------------------------
    Return a lazily initialized singleton homelab_queue.QueueClient.
    Returns None when homelab_queue is unavailable, unconfigured, or fails to open.
    -------------------------------------------------------
    Returns:
       client - open QueueClient singleton or None (Optional[QueueClient])
    -------------------------------------------------------
    """
    global _queue_client

    with _client_lock:
        if _queue_client is not None:
            return _queue_client

        dsn = build_queue_dsn()
        if not dsn:
            logger.warning(
                "homelab-queue DSN is not configured; queue operations are disabled."
            )
            return None

        try:
            from homelab_queue import QueueClient
        except ImportError as exc:
            logger.warning(
                f"homelab_queue package is unavailable; queue operations disabled: {exc}"
            )
            return None

        client = None
        try:
            client = QueueClient.from_dsn(dsn, min_pool_size=1, max_pool_size=5)
            client.open(wait=True)
        except Exception as exc:
            logger.warning(f"Failed to connect to homelab-queue: {exc}")
            if client is not None:
                try:
                    client.close()
                except Exception as close_exc:
                    logger.warning(
                        f"Error closing failed homelab-queue client: {close_exc}"
                    )
            return None

        _queue_client = client
        return _queue_client


def close_queue_client() -> None:
    """
    -------------------------------------------------------
    Close and reset the singleton homelab_queue.QueueClient if open.
    -------------------------------------------------------
    """
    global _queue_client

    with _client_lock:
        if _queue_client is not None:
            try:
                _queue_client.close()
            except Exception as exc:
                logger.warning(f"Error closing homelab-queue client: {exc}")
            finally:
                _queue_client = None
