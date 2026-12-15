"""Capable-machine background worker package for Automatic Sniffle."""

from typing import Any

from app.worker.handlers import handle_job

__all__ = [
    "handle_job",
    "process_one",
    "run_once",
    "scan_missing",
]


def __getattr__(name: str) -> Any:
    """Lazily resolve CLI helpers so ``python -m app.worker.cli`` avoids runpy warnings."""
    if name in {"process_one", "run_once", "scan_missing"}:
        from app.worker import cli

        return getattr(cli, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
