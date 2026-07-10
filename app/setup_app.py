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
        dependencies=[Depends(verify_request)],
    )
    logger.info("printing")
    app.include_router(router)
    return app
