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
from typing import Any, Mapping, Optional
from uuid import UUID, uuid5
from psycopg2.extras import register_uuid, RealDictCursor
from app.utils.logger import get_logger
from ..conn import get_postgres_conn, get_postgres_engine
from pydantic import BaseModel
from sqlmodel import SQLModel

# Constants
logger = get_logger(__name__, "info")
register_uuid()
POST_DB = os.getenv("POSTGRES_DB") or "automatic_sniffle"
SNIFFLE_USER_NAMESPACE = UUID("7f3b5c1a-4b2e-4f88-9c6a-8d7e9f012345")


def get_db_name() -> str:
    """
    -------------------------------------------------------
    Returns the configured PostgreSQL database name.
    -------------------------------------------------------
    Returns:
        db_name - Active PostgreSQL database name (str)
    -------------------------------------------------------
    """
    return POST_DB


class AccessDeniedError(Exception):
    """
    -------------------------------------------------------
    Custom exception raised when a user is denied access to a resource.
    -------------------------------------------------------
    """

    pass


def normalize_uuid(value: Any) -> UUID:
    """
    -------------------------------------------------------
    Normalizes a value to a UUID object.
    -------------------------------------------------------
    Parameters:
        value - The value to normalize (Any)
    Returns:
        uuid - The normalized UUID object (UUID)
    -------------------------------------------------------
    """
    return value if isinstance(value, UUID) else UUID(str(value))


def normalize_user_id(raw_id: UUID | str) -> UUID:
    """
    -------------------------------------------------------
    Normalizes a user identifier (UUID or Clerk user_... string)
    into a deterministic UUID.
    -------------------------------------------------------
    Parameters:
        raw_id - UUID or external user ID string (UUID | str)
    Returns:
        user_uuid - Normalized or deterministic UUIDv5 (UUID)
    -------------------------------------------------------
    """
    if raw_id is None:
        raise ValueError("User ID cannot be None")
    try:
        return normalize_uuid(raw_id)
    except (ValueError, TypeError, AttributeError):
        text = str(raw_id).strip()
        if not text:
            raise ValueError("User ID cannot be empty")
        return uuid5(SNIFFLE_USER_NAMESPACE, text)


def normalize_text(value: Any) -> str:
    """
    -------------------------------------------------------
    Normalizes a value to a string.
    -------------------------------------------------------
    Parameters:
        value - The value to normalize (Any)
    Returns:
        text - The normalized string (str)
    -------------------------------------------------------
    """
    if value is None:
        return ""
    return str(value).strip()


def normalize_uuid_list(values: Any) -> list[UUID]:
    """
    -------------------------------------------------------
    Normalizes a list of values to a list of UUID objects.
    -------------------------------------------------------
    Parameters:
        values - The list of values to normalize (Any)
    Returns:
        uuids - The normalized list of UUID objects (list[UUID])
    -------------------------------------------------------
    """
    if not values:
        return []
    return [normalize_uuid(value) for value in values]


def run(query: str, params: Optional[Mapping[str, Any]] = None) -> None:
    """
    -------------------------------------------------------
    Executes a query without returning any results.
    -------------------------------------------------------
    Parameters:
        query - The SQL query to execute (str)
        params - The parameters for the SQL query (Mapping[str, Any], optional)
    -------------------------------------------------------
    """
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor() as cursor:
            cursor.execute(query, params)
        conn.commit()
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()


def fetch_one(
    query: str, params: Optional[Mapping[str, Any]] = None
) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Fetches a single row from the database.
    -------------------------------------------------------
    Parameters:
       query - The SQL query to execute (str)
       params - The parameters for the SQL query (Mapping[str, Any], optional)
    Returns:
       row - The fetched row (dict[str, Any])
    -------------------------------------------------------
    """
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)
            row = cursor.fetchone()
            conn.commit()
            return dict(row) if row else {}
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()



def fetch_all(
    query: str, params: Optional[Mapping[str, Any]] = None
) -> list[dict[str, Any]]:
    """
    -------------------------------------------------------
    Fetches all rows from the database.
    -------------------------------------------------------
    Parameters:
       query - The SQL query to execute (str)
       params - The parameters for the SQL query (Mapping[str, Any], optional)
    Returns:
       rows - The fetched rows (list[dict[str, Any]])
    -------------------------------------------------------
    """
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)
            rows = cursor.fetchall()
            conn.commit()
            return [dict(row) for row in rows] if rows else []
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

def upsert_one(
    query: str, params: Optional[Mapping[str, Any]] = None
) -> Optional[dict[str, Any]]:
    """
    -------------------------------------------------------
    Upserts a single row into the database.
    -------------------------------------------------------
    Parameters:
       query - The SQL query to execute (str)
       params - The parameters for the SQL query (Mapping[str, Any], optional)
    Returns:
       row - The updated or inserted row (dict[str, Any])
    -------------------------------------------------------
    """
    conn = get_postgres_conn(POST_DB)
    try:
        with conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, params)
            row = cursor.fetchone()
            conn.commit()
            return dict(row) if row else {}
    except Exception as e:
        logger.error(f"Error executing query: {e}")
        conn.rollback()
        raise
    finally:
        conn.close()

def ensure_table_exists(model: BaseModel) -> None:
    """
    -------------------------------------------------------
    Ensures that the table for the given model exists in the database.
    -------------------------------------------------------
    Parameters:
       model - The SQLAlchemy model for which to ensure table existence (BaseModel)
    -------------------------------------------------------
    """
    logger.info(f"Validating table for model {model.__name__} exists in the database.")
    SQLModel.metadata.create_all(
        get_postgres_engine(POST_DB), tables=[model.__table__], checkfirst=True
    )
