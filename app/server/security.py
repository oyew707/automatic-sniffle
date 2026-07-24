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
logger = get_logger(__name__, "info")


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
    else:
        # Explicitly mark as unauthenticated guest
        request.state.user_id = None
        request.state.user_payload = None
    return True
