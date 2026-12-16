"""
-------------------------------------------------------
Root level endpoint for the Automatic Sniffle API.
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""
# Imports
import os
from dotenv import load_dotenv
from fastapi import APIRouter, status, HTTPException
from app.utils.logger import get_logger
from fastapi.responses import PlainTextResponse

# Constants
WD = os.getcwd()
load_dotenv()
logger = get_logger(__name__, "info")
router = APIRouter()


@router.get("/api/health", status_code=status.HTTP_200_OK)
def health_check():
    """
    -------------------------------------------------------
    Retrieve service health status.
    -------------------------------------------------------
    Returns:
      status - service health status payload (dict)
    -------------------------------------------------------
    """
    return {"status": "ok"}

@router.get("/", status_code=status.HTTP_200_OK)
def read_root():
    """
    -------------------------------------------------------
    Retrieve the root endpoint.
    -------------------------------------------------------
    Returns:
      message - greeting message (dict)
    -------------------------------------------------------
    """
    logger.info("Hit Endpoint")
    return {"Hello": "World"}


@router.get(
    "/robots.txt", response_class=PlainTextResponse, status_code=status.HTTP_200_OK
)
def get_robots_txt():
    """
    -------------------------------------------------------
    Retrieve the contents of the robots.txt file.
    -------------------------------------------------------
    Returns:
      robots_txt - contents of the robots.txt file (str)
    -------------------------------------------------------
    """
    logger.info(
        "Getting robots.txt file",
    )
    try:
        robot_file = os.path.join(WD, "docs/robots.txt")
        with open(robot_file, "+r") as fp:
            contents = fp.readlines()
    except Exception as e:
        logger.error(
            f"Error occurred while fetching robots.txt file: {str(e)}",
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Error occurred while fetching robots.txt file",
        )
    return "\n".join(contents)
