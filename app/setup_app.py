"""
-------------------------------------------------------
Sets up the Backend Application and its API Endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
from contextlib import asynccontextmanager
import os
import re

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.db.repository.base_db import ensure_table_exists
from app.db.schema import (
    Artist,
    Embed,
    Playlist,
    PlaylistSong,
    Song,
    User,
    UserLike,
    UserListens,
)
from app.queue.client import close_queue_client
from app.server.router.admin import router as admin_router
from app.server.router.artists import router as artists_router
from app.server.router.playlists import router as playlists_router
from app.server.router.songs import router as songs_router
from app.server.router.system import router as system_router
from app.server.router.users import router as users_router
from .utils.logger import get_logger

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
APP_HOST = os.getenv("APP_HOST", "localhost") or "localhost"

_TABLE_MODELS = (
    User,
    Artist,
    Song,
    Playlist,
    Embed,
    PlaylistSong,
    UserLike,
    UserListens,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    -------------------------------------------------------
    Ensure DB tables exist on startup (best-effort) and close QueueClient on shutdown.
    -------------------------------------------------------
    Parameters:
       app - FastAPI application instance (FastAPI)
    Returns:
       result - async lifespan context iterator (AsyncIterator[None])
    -------------------------------------------------------
    """
    del app
    try:
        for model in _TABLE_MODELS:
            ensure_table_exists(model)
    except Exception as exc:
        logger.warning(f"Skipping startup table initialization: {exc}")

    try:
        yield
    finally:
        close_queue_client()

def create_app() -> FastAPI:
    """
    -------------------------------------------------------
    Initializes the FastAPI application and sets up the API endpoints.
    -------------------------------------------------------
    Returns:
       app - Backend application instance (FastAPI)
    -------------------------------------------------------
    """
    app = FastAPI(
        title=os.getenv("PROJECT_NAME") or "Automatic Sniffle",
        redirect_slashes=True,
        version=os.getenv("APP_VERSION", "1.0"),
        lifespan=lifespan,
    )
    logger.info("Backend application initialized successfully.")

    host_value = os.getenv("APP_HOST", APP_HOST) or "localhost"
    frontend_host = re.escape(host_value)
    logger.debug(f"Frontend host for CORS: {frontend_host}")
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=(
            r"^https?:\/\/(localhost|127\.0\.0\.1|{0}|([a-zA-Z0-9-]+\.)*madebystein\.dev)(:\d{{1,5}})?$"
        ).format(frontend_host),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(system_router)
    app.include_router(admin_router)
    app.include_router(artists_router)
    app.include_router(songs_router)
    app.include_router(playlists_router)
    app.include_router(users_router)
    return app
