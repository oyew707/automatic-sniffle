"""
-------------------------------------------------------
Capable-machine background worker package for Automatic Sniffle
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from typing import Any

from app.worker.handlers import handle_job

# Constants
__all__ = [
    "handle_job",
    "process_one",
    "run_once",
    "scan_missing",
]


def __getattr__(name: str) -> Any:
    """
    -------------------------------------------------------
    Lazily resolve CLI helpers so python -m app.worker.cli avoids runpy warnings.
    -------------------------------------------------------
    Parameters:
       name - attribute name requested on the worker package (str)
    Returns:
       attr - resolved CLI helper function (Any)
    -------------------------------------------------------
    """
    if name in {"process_one", "run_once", "scan_missing"}:
        from app.worker import cli

        return getattr(cli, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
