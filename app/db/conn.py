"""
-------------------------------------------------------
Connections to databased
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""

# Imports
from typing import Optional
from urllib.parse import quote_plus
from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from dotenv import version
from pymongo import MongoClient
import psycopg2
import boto3
from botocore.client import Config
from app.utils.logger import get_logger
import json
import os

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)
MONGO_HOST = os.getenv("NOSQLDB_HOST", "localhost")
MONGO_PORT = os.getenv("NOSQLDB_PORT", "27017")
POSTGRES_HOST = os.getenv("RELDB_HOST", "localhost")
POSTGRES_PORT = os.getenv("RELDB_PORT", "5432")
OBJSTORE_HOST = os.getenv("OBJSTORE_HOST", "localhost")
OBJSTORE_PORT = os.getenv("OBJSTORE_PORT", "3900")


def get_mongo_conn(db: Optional[str] = None) -> MongoClient:
    """
    -------------------------------------------------------
    Gets a mongodb client with connection to the database
    -------------------------------------------------------
    Parameters:
       db - name of the database to connect to (str, optional)
    Returns:
       client - MongoClient object connected to the database (MongoClient)
    -------------------------------------------------------
    """
    username = os.getenv("NOSQLDB_USER")
    password = os.getenv("NOSQLDB_PASS")

    assert username is not None, "Please set username to NOSQLDB_USER env variable"
    assert password is not None, "Please set password to NOSQLDB_PASS env variable"
    uri = (
        f"mongodb://{quote_plus(username)}:{quote_plus(password)}@{MONGO_HOST}:{MONGO_PORT}/"
        + (f"{db}" if db else "")
    )
    return MongoClient(uri)


def get_postgres_conn(db: Optional[str] = "postgres") -> psycopg2.extensions.connection:
    """
    -------------------------------------------------------
    Gets a postgresql connection
    -------------------------------------------------------
    Parameters:
       db - name of the database to connect to (str, default: 'postgres')
    Returns:
       conn - psycopg2 connection object connected to the database (psycopg2.connection)
    -------------------------------------------------------
    """
    username = os.getenv("RELDB_USER")
    password = os.getenv("RELDB_PASS")

    assert username is not None, "Please set username to RELDB_USER env variable"
    assert password is not None, "Please set password to RELDB_PASS env variable"
    logger.info(f"Connecting to PostgreSQL database '{db}' at {POSTGRES_HOST}:{POSTGRES_PORT} with user '{username}'.")
    return psycopg2.connect(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        user=username,
        password=password,
        database=db,
    )


def get_postgres_engine(db: Optional[str] = "postgres") -> Engine:
    """
    -------------------------------------------------------
    Gets a postgresql engine
    -------------------------------------------------------
    Parameters:
       db - name of the database to connect to (str, default: 'postgres')
    Returns:
       engine - sqlalchemy engine object connected to the database (sqlalchemy.engine.Engine)
    -------------------------------------------------------
    """

    username = os.getenv("RELDB_USER")
    password = os.getenv("RELDB_PASS")

    assert username is not None, "Please set username to RELDB_USER env variable"
    assert password is not None, "Please set password to RELDB_PASS env variable"

    engine = create_engine(
        f"postgresql://{username}:{password}@{POSTGRES_HOST}:{POSTGRES_PORT}/{db}"
    )
    return engine


def get_s3_client() -> boto3.client:
    """
    -------------------------------------------------------
    Gets a boto3 S3 client. Garage is a local S3 compatible object storage service
    -------------------------------------------------------
    Parameters:
       None
    Returns:
       client - boto3 S3 client object (boto3.client)
    -------------------------------------------------------
    """
    # Setup Garage object storage service (local S3 compatible)
    # - Find node ID: docker exec object_store /garage status
    # # Assign layout capabilities to the garage client and storage
    # docker exec object_store /garage layout assign -z dc1 -c 50G 392f946aa7c370fe
    # #  Apply the layout changes
    # docker exec object_store /garage layout apply --version 1
    # Create buckets, access key and secrets. (like s3)
    # docker exec object_store /garage key create automatic-sniffle-key
    # docker exec object_store /garage bucket create music-catalog
    # docker exec object_store /garage bucket allow music-catalog --key automatic-sniffle-key --read --write --owner

    access_key = os.getenv("AWS_ACCESS_KEY_ID")
    secret_key = os.getenv("AWS_SECRET_ACCESS_KEY")
    region = os.getenv("AWS_DEFAULT_REGION")

    assert access_key is not None, "Please set access key to AWS_ACCESS_KEY_ID env variable"
    assert secret_key is not None, "Please set secret key to AWS_SECRET_ACCESS_KEY env variable"
    assert region is not None, "Please set region to AWS_DEFAULT_REGION env variable"

    s3_client = boto3.client(
        "s3",
        endpoint_url=f"http://{OBJSTORE_HOST}:{OBJSTORE_PORT}",
        aws_access_key_id=access_key,
        aws_secret_access_key=secret_key,
        region_name=region,
        config=Config(s3={"addressing_style": "path"}),
    )
    return s3_client
