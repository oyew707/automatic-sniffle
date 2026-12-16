"""
-------------------------------------------------------
Connections to databases and object storage
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = \"2026-12-15\"
-------------------------------------------------------
"""

# Imports
import os
from typing import Optional
from urllib.parse import quote_plus
import boto3
from botocore.client import Config
import psycopg2
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from app.utils.logger import get_logger

# Constants
logger = get_logger(__name__, "info")
DEFAULT_POSTGRES_DB = "automatic_sniffle"
POSTGRES_HOST = os.getenv("RELDB_HOST", "localhost")
POSTGRES_PORT = os.getenv("RELDB_PORT", "5432")
OBJSTORE_HOST = os.getenv("OBJSTORE_HOST", "localhost")
OBJSTORE_PORT = os.getenv("OBJSTORE_PORT", "3900")
_INITIAL_POSTGRES_HOST = POSTGRES_HOST
_INITIAL_POSTGRES_PORT = POSTGRES_PORT
_INITIAL_OBJSTORE_HOST = OBJSTORE_HOST
_INITIAL_OBJSTORE_PORT = OBJSTORE_PORT


def _resolve_setting(
    current_val: str, initial_val: str, env_var: str, default: str
) -> str:
    """
    -------------------------------------------------------
    Honor monkeypatched module attributes, else resolve dynamically from env.
    -------------------------------------------------------
    Parameters:
       current_val - current val (str)
       initial_val - initial val (str)
       env_var - env var (str)
       default - fallback value when the field is absent (str)
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    if current_val != initial_val:
        return current_val
    return os.getenv(env_var) or default


def _get_postgres_credentials() -> tuple[str, str]:
    """
    -------------------------------------------------------
    Read PostgreSQL credentials with fallback from RELDB_* to POSTGRES_*.
    -------------------------------------------------------
    Returns:
       result - returned value (tuple[str, str])
    -------------------------------------------------------
    """
    username = os.getenv("RELDB_USER") or os.getenv("POSTGRES_USERNAME")
    password = os.getenv("RELDB_PASS") or os.getenv("POSTGRES_PASSWORD")
    assert username is not None, "Please set username to RELDB_USER or POSTGRES_USERNAME env variable"
    assert password is not None, "Please set password to RELDB_PASS or POSTGRES_PASSWORD env variable"
    return username, password


def get_postgres_conn(db: Optional[str] = None) -> psycopg2.extensions.connection:
    """
    -------------------------------------------------------
    Gets a postgresql connection
    -------------------------------------------------------
    Parameters:
       db - name of the database to connect to (str, optional; defaults to POSTGRES_DB env or 'automatic_sniffle')
    Returns:
       conn - psycopg2 connection object connected to the database (psycopg2.connection)
    -------------------------------------------------------
    """
    db = db or os.getenv("POSTGRES_DB") or DEFAULT_POSTGRES_DB
    username, password = _get_postgres_credentials()
    host = _resolve_setting(POSTGRES_HOST, _INITIAL_POSTGRES_HOST, "RELDB_HOST", "localhost")
    port = _resolve_setting(POSTGRES_PORT, _INITIAL_POSTGRES_PORT, "RELDB_PORT", "5432")
    logger.info(
        f"Connecting to PostgreSQL database '{db}' at {host}:{port} with user '{username}'."
    )
    return psycopg2.connect(
        host=host,
        port=port,
        user=username,
        password=password,
        database=db,
    )


def get_postgres_engine(db: Optional[str] = None) -> Engine:
    """
    -------------------------------------------------------
    Gets a postgresql engine
    -------------------------------------------------------
    Parameters:
       db - name of the database to connect to (str, optional; defaults to POSTGRES_DB env or 'automatic_sniffle')
    Returns:
       engine - sqlalchemy engine object connected to the database (sqlalchemy.engine.Engine)
    -------------------------------------------------------
    """
    db = db or os.getenv("POSTGRES_DB") or DEFAULT_POSTGRES_DB
    username, password = _get_postgres_credentials()
    host = _resolve_setting(POSTGRES_HOST, _INITIAL_POSTGRES_HOST, "RELDB_HOST", "localhost")
    port = _resolve_setting(POSTGRES_PORT, _INITIAL_POSTGRES_PORT, "RELDB_PORT", "5432")

    engine = create_engine(
        f"postgresql://{quote_plus(username)}:{quote_plus(password)}@{host}:{port}/{db}"
    )
    return engine


def get_s3_client() -> boto3.client:
    """
    -------------------------------------------------------
    Gets a boto3 S3 client. Garage is a local S3 compatible object storage service
    -------------------------------------------------------
    Returns:
       client - boto3 S3 client object (boto3.client)
    -------------------------------------------------------
    """
    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    region = os.getenv("AWS_DEFAULT_REGION")

    assert access_key is not None, "Please set access key to AWS_ACCESS_KEY_ID env variable"
    assert secret_key is not None, "Please set secret key to AWS_SECRET_ACCESS_KEY env variable"
    assert region is not None, "Please set region to AWS_DEFAULT_REGION env variable"

    host = _resolve_setting(OBJSTORE_HOST, _INITIAL_OBJSTORE_HOST, "OBJSTORE_HOST", "localhost")
    port = _resolve_setting(OBJSTORE_PORT, _INITIAL_OBJSTORE_PORT, "OBJSTORE_PORT", "3900")

    s3_client = boto3.client(
        "s3",
        endpoint_url=f"http://{host}:{port}",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region,
        config=Config(s3={"addressing_style": "path"}),
    )
    return s3_client
