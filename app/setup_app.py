"""
-------------------------------------------------------
[Program Description]
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
import os
from app.server.router import router
from fastapi import FastAPI
from .utils.logger import get_logger

# Constants
logger = get_logger(__name__, "info")

for key, value in os.environ.items():
   logger.info(f"{key}: {value}")

def create_app():
    """
    -------------------------------------------------------
    [Function Description]
    -------------------------------------------------------
    Parameters:
       [parameter name - parameter description (parameter type and constraints)]
    Returns:
       [return value name - return value description (return value type)]
    -------------------------------------------------------
    """
    app = FastAPI(
        title=os.getenv('PROJECT_NAME'),
        redirect_slashes=True,
        version=os.getenv("APP_VERSION")
    )
    logger.info("printing")
    setup_routers(app)
    return app


def setup_routers(app: FastAPI):
    """
    -------------------------------------------------------
    [Function Description]
    -------------------------------------------------------
    Parameters:
       [parameter name - parameter description (parameter type and constraints)]

    -------------------------------------------------------
    """
    app.include_router(router)