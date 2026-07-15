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
from app.server.router import router, verify_request
from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from .utils.logger import get_logger
import re

# Constants
logger = get_logger(__name__, "debug")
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
        version=os.getenv("APP_VERSION"),
        # dependencies=[Depends(verify_request)],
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
    app.include_router(router)
    return app
