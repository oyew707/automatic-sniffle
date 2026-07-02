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
from dotenv import load_dotenv
from fastapi import APIRouter, status
from app.utils.logger import get_logger
from fastapi.responses import PlainTextResponse

# Constants
WD = os.getcwd()
load_dotenv()
logger = get_logger(__name__, "info")
router = APIRouter()


@router.get("/", status_code=status.HTTP_200_OK)
def read_root():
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
    logger.info("Hit Endpoint")
    return {"Hello": "World"}

@router.get("/robots.txt", response_class=PlainTextResponse, status_code=status.HTTP_200_OK)
def get_robots_txt():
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
    robot_file = os.path.join(WD, "docs/robots.txt")
    with open(robot_file, "+r") as fp:
        contents = fp.readlines()
    return "\n".join(contents)

