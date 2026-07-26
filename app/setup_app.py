"""
-------------------------------------------------------
Setupss the Backend Application and its API Endpoints
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
import os
from app.server.router.artists import router as artists_router
from app.server.router.songs import router as songs_router
from app.server.router.playlists import router as playlists_router
from app.server.router.users import router as users_router
from app.server.router.system import router as system_router
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .utils.logger import get_logger
import re

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
APP_HOST = os.getenv("APP_HOST",)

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
        title=os.getenv('PROJECT_NAME'),
        redirect_slashes=True,
        version=os.getenv("APP_VERSION", "1.0"),
    )
    logger.info("Backend application initialized successfully.")
    frontend_host = re.escape(APP_HOST)
    logger.debug(f"Frontend host for CORS: {frontend_host}")
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"^https?:\/\/(localhost|127\.0\.0\.1|{0})(:\d{{1,5}})?$".format(frontend_host),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(artists_router)
    app.include_router(songs_router)
    app.include_router(playlists_router)
    app.include_router(users_router)
    app.include_router(system_router)
    return app
