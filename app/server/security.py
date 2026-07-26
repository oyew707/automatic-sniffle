"""
-------------------------------------------------------
Authentication and request verification module for the Automatic Sniffle API.
-------------------------------------------------------
Author:  Einstein Oyewole
Email:   eo2233@nyu.edu
-------------------------------------------------------
"""
# Imports
import os
from clerk_backend_api import Clerk
from clerk_backend_api.security.types import AuthenticateRequestOptions
from fastapi import Request
from app.utils.logger import get_logger

# Constants
clerk_client = Clerk(bearer_auth=os.getenv("CLERK_SECRET_KEY"))
loglevel = os.getenv("LOGLEVEL", "info")
logger = get_logger(__name__, loglevel)


async def verify_request(request: Request):
    """
    -------------------------------------------------------
    Verify the request has a request ID and is authenticated.
    -------------------------------------------------------
    Parameters:
      request - incoming request object (Request)
    """
    request_state = clerk_client.authenticate_request(
        request,
        AuthenticateRequestOptions()
    )
    if request_state.is_signed_in:
        # The 'sub' claim is the user's Clerk ID
        request.state.user_id = request_state.payload.get("sub")
        # Optional: Save the whole payload if you need roles/metadata later
        request.state.user_payload = request_state.payload 
        try:
            user_response = clerk_client.users.get(user_id=request.state.user_id)
            first_name = user_response.first_name if user_response.first_name else ""
            last_name = user_response.last_name if user_response.last_name else ""
            metadata = user_response.public_metadata or {}
            request.state.user_role = metadata.get("role")
            request.state.user_name = user_response.username if user_response.username else ""
            request.state.full_name = f"{first_name or ''} {last_name or ''}".strip()
        except Exception as e:
            logger.error(f"Error fetching user details from Clerk: {e}")
            request.state.user_name = ""
            request.state.full_name = ""
            request.state.user_role = None
        logger.info(
            f"Request verified for user_id: {request.state.user_id}, username: {request.state.user_name}, full_name: {request.state.full_name}"
        )
    else:
        logger.warning(
                    "Request verification failed: No valid Clerk session found. Marking as unauthenticated guest."
                )
        # Explicitly mark as unauthenticated guest
        request.state.user_id = None
        request.state.user_payload = None
        request.state.user_role = None
    return True
