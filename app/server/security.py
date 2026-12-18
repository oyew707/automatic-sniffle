"""
-------------------------------------------------------
Authentication and request verification module for the Automatic Sniffle API.
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
__updated__ = "2026-12-15"
-------------------------------------------------------
"""

# Imports
import os
import threading
import time
from types import SimpleNamespace
from typing import Any, Optional

from clerk_backend_api import Clerk
from clerk_backend_api.security.types import AuthenticateRequestOptions
from fastapi import Depends, HTTPException, Request, status
from starlette.datastructures import Headers

from app.db.repository.base_db import normalize_user_id
from app.utils.logger import get_logger

# Constants
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)

USER_CACHE_TTL_SECONDS = 300
clerk_client: Optional[Clerk] = None
_clerk_lock = threading.Lock()
_user_cache: dict[str, tuple[float, dict[str, Any]]] = {}
_user_cache_lock = threading.Lock()


def get_clerk_client() -> Optional[Clerk]:
    """
    -------------------------------------------------------
    Return a lazily initialized Clerk client, or None when unconfigured.
    -------------------------------------------------------
    Returns:
       result - returned value (Optional[Clerk])
    -------------------------------------------------------
    """
    global clerk_client

    if clerk_client is not None:
        return clerk_client

    with _clerk_lock:
        if clerk_client is not None:
            return clerk_client
        secret_key = (os.getenv("CLERK_SECRET_KEY") or "").strip()
        if not secret_key:
            return None
        clerk_client = Clerk(bearer_auth=secret_key)
        return clerk_client


def clear_user_cache() -> None:
    """
    -------------------------------------------------------
    Clear the in-memory Clerk user profile cache.
    -------------------------------------------------------
    """
    with _user_cache_lock:
        _user_cache.clear()


def _get_admin_user_ids() -> set[str]:
    """
    -------------------------------------------------------
    Parse ADMIN_USER_IDS from environment dynamically at request time.
    -------------------------------------------------------
    Returns:
       result - returned value (set[str])
    -------------------------------------------------------
    """
    raw = os.getenv("ADMIN_USER_IDS", "")
    return {item.strip() for item in raw.split(",") if item.strip()}


def _set_guest_state(request: Request) -> None:
    """
    -------------------------------------------------------
    Populate request.state for an unauthenticated guest.
    -------------------------------------------------------
    Parameters:
       request - incoming FastAPI request object (Request)
    -------------------------------------------------------
    """
    request.state.user_id = None
    request.state.user_uuid = None
    request.state.user_payload = None
    request.state.user_role = None
    request.state.is_admin = False
    request.state.user_name = ""
    request.state.full_name = ""


def _build_auth_request(request: Request) -> Any:
    """
    -------------------------------------------------------
    Forward ?token=<jwt> as a synthetic Bearer header on /api/stream/* requests.
    -------------------------------------------------------
    Parameters:
       request - incoming FastAPI request object (Request)
    Returns:
       result - returned value (Any)
    -------------------------------------------------------
    """
    auth_header = (request.headers.get("Authorization") or "").strip()
    if auth_header:
        return request

    if not request.url.path.startswith("/api/stream/"):
        return request

    query_token = (request.query_params.get("token") or "").strip()
    if not query_token:
        return request

    merged_headers = dict(request.headers)
    merged_headers["authorization"] = f"Bearer {query_token}"
    return SimpleNamespace(
        headers=Headers(merged_headers),
        url=request.url,
        method=request.method,
    )


def _get_clerk_user_details(client: Clerk, user_id: str) -> dict[str, Any]:
    """
    -------------------------------------------------------
    Fetch Clerk user profile/metadata with a 5-minute in-memory TTL cache.
    -------------------------------------------------------
    Parameters:
       client - client (Clerk)
       user_id - authenticated user identifier (str)
    Returns:
       result - returned value (dict[str, Any])
    -------------------------------------------------------
    """
    now = time.monotonic()
    with _user_cache_lock:
        cached_entry = _user_cache.get(user_id)
        if cached_entry is not None and now < cached_entry[0]:
            return cached_entry[1]

    try:
        user_response = client.users.get(user_id=user_id)
        first_name = getattr(user_response, "first_name", None) or ""
        last_name = getattr(user_response, "last_name", None) or ""
        user_name = getattr(user_response, "username", None) or ""
        raw_public_meta = getattr(user_response, "public_metadata", None)
        public_metadata = (
            dict(raw_public_meta) if isinstance(raw_public_meta, dict) else {}
        )
        details = {
            "user_name": user_name,
            "full_name": f"{first_name} {last_name}".strip(),
            "public_metadata": public_metadata,
        }
    except Exception as exc:
        logger.error(f"Error fetching user details from Clerk: {exc}")
        return {"user_name": "", "full_name": "", "public_metadata": {}}

    with _user_cache_lock:
        _user_cache[user_id] = (time.monotonic() + USER_CACHE_TTL_SECONDS, details)
    return details


async def verify_request(request: Request) -> bool:
    """
    -------------------------------------------------------
    Verify the incoming request via Clerk and populate request.state.
    Supports Authorization Bearer header, __session cookie, and ?token=<jwt>
    on /api/stream/* routes.
    -------------------------------------------------------
    Parameters:
      request - incoming request object (Request)
    Returns:
      verified - Always True after setting guest or signed-in state (bool)
    -------------------------------------------------------
    """
    client = get_clerk_client()
    if client is None:
        _set_guest_state(request)
        return True

    auth_request = _build_auth_request(request)
    try:
        request_state = client.authenticate_request(
            auth_request,
            AuthenticateRequestOptions(),
        )
    except Exception as exc:
        logger.error(f"Error authenticating request with Clerk: {exc}")
        _set_guest_state(request)
        return True

    payload = getattr(request_state, "payload", None)
    user_id = payload.get("sub") if isinstance(payload, dict) else None
    if not getattr(request_state, "is_signed_in", False) or not user_id:
        _set_guest_state(request)
        return True

    details = _get_clerk_user_details(client, user_id)
    payload_role = payload.get("role") if isinstance(payload, dict) else None
    public_role = details["public_metadata"].get("role")
    if payload_role == "admin" or public_role == "admin":
        user_role = "admin"
    else:
        user_role = payload_role or public_role

    request.state.user_id = user_id
    request.state.user_uuid = normalize_user_id(user_id)
    request.state.user_payload = payload
    request.state.user_role = user_role
    request.state.is_admin = (
        user_role == "admin" or user_id in _get_admin_user_ids()
    )
    request.state.user_name = details["user_name"]
    request.state.full_name = details["full_name"]
    return True


async def require_auth(request: Request, _=Depends(verify_request)) -> str:
    """
    -------------------------------------------------------
    FastAPI dependency requiring an authenticated Clerk user (401 otherwise).
    -------------------------------------------------------
    Parameters:
       request - incoming FastAPI request object (Request)
       _ - input parameter (Any)
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    return user_id


async def require_admin(request: Request, _=Depends(verify_request)) -> str:
    """
    -------------------------------------------------------
    FastAPI dependency requiring an authenticated admin user (401/403 otherwise).
    -------------------------------------------------------
    Parameters:
       request - incoming FastAPI request object (Request)
       _ - input parameter (Any)
    Returns:
       result - returned value (str)
    -------------------------------------------------------
    """
    user_id = getattr(request.state, "user_id", None)
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
        )
    if not getattr(request.state, "is_admin", False):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin privileges required",
        )
    return user_id
