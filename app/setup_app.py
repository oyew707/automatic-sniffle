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

# Constants
logger = get_logger(__name__, "info")

for key, value in os.environ.items():
   logger.info(f"{key}: {value}")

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
    app.add_middleware(
        CORSMiddleware,
        allow_origin_regex=r"^https?:\/\/(localhost|127\.0\.0\.1)(:\d{1,5})?$",
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app
