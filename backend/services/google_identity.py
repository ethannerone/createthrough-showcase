"""Verification of Google ID tokens for Sign in with Google.

The /auth/session endpoint is public. Anything the caller says about who they
are — an email address, a Google subject ID — is a claim, not evidence. The
only evidence is an ID token Google signed, so that is what this verifies.
"""

import logging

from fastapi import HTTPException
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token as google_id_token

from config import settings

logger = logging.getLogger(__name__)

# Google mints ID tokens with one of these two issuers.
_ISSUERS = ("accounts.google.com", "https://accounts.google.com")

_request = google_requests.Request()


def verify_google_id_token(token: str | None) -> dict:
    """Return the verified claims, or raise HTTPException.

    Verifies the signature against Google's published keys, that the token was
    minted for this app (`aud`), that Google issued it, and that it has not
    expired. google-auth performs those checks and raises ValueError otherwise.
    """
    if not settings.google_client_id:
        # Failing closed matters more than a helpful error: without an audience
        # to pin the token to, a token minted for any other app would pass.
        logger.error("Google sign-in attempted but GOOGLE_CLIENT_ID is not set")
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")

    if not token:
        raise HTTPException(status_code=401, detail="Missing Google ID token")

    try:
        claims = google_id_token.verify_oauth2_token(
            token, _request, settings.google_client_id
        )
    except ValueError as exc:
        logger.warning("Rejected Google ID token: %s", exc)
        raise HTTPException(status_code=401, detail="Invalid Google ID token") from exc

    if claims.get("iss") not in _ISSUERS:
        raise HTTPException(status_code=401, detail="Invalid Google ID token")

    if not claims.get("email"):
        raise HTTPException(status_code=401, detail="Google ID token has no email")

    # Without this, an account on a domain the user does not control could be
    # linked to an existing user who does.
    if not claims.get("email_verified"):
        raise HTTPException(
            status_code=401, detail="This Google account's email is not verified"
        )

    return claims
