"""Meta (Instagram) platform callbacks.

Meta requires two endpoints before an app can pass review:

* **Deauthorize callback** — fired when a user removes the app from their
  Instagram/Facebook settings. We revoke the stored tokens.
* **Data deletion request callback** — fired when a user requests deletion of
  their data through Meta. Must return a status URL and a confirmation code.

Both receive a ``signed_request``: ``base64url(signature).base64url(payload)``
where the signature is HMAC-SHA256 of the *encoded payload string* keyed with
the app secret. An unverified signed_request is untrusted input, so the
signature is checked before anything is deleted.
"""
import base64
import binascii
import hashlib
import hmac
import json
import uuid

from fastapi import APIRouter, Form, HTTPException
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from fastapi import Depends
from models.connection import PlatformConnection
from models.post import Post

router = APIRouter(prefix="/webhooks/meta", tags=["webhooks"])


def _b64url_decode(segment: str) -> bytes:
    # Meta strips the '=' padding; restore it before decoding.
    padding = "=" * (-len(segment) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def parse_signed_request(signed_request: str, app_secret: str) -> dict:
    """Return the decoded payload, or raise ValueError if the signature is bad."""
    if not app_secret:
        raise ValueError("App secret is not configured")
    try:
        encoded_sig, encoded_payload = signed_request.split(".", 1)
        expected_sig = _b64url_decode(encoded_sig)
        payload_bytes = _b64url_decode(encoded_payload)
    except (ValueError, binascii.Error):
        raise ValueError("Malformed signed_request")

    actual_sig = hmac.new(
        app_secret.encode(), encoded_payload.encode(), hashlib.sha256
    ).digest()
    if not hmac.compare_digest(expected_sig, actual_sig):
        raise ValueError("Invalid signed_request signature")

    try:
        payload = json.loads(payload_bytes.decode())
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError("signed_request payload is not valid JSON")
    if not isinstance(payload, dict):
        raise ValueError("signed_request payload is not an object")
    return payload


def _instagram_user_id(signed_request: str) -> str:
    try:
        payload = parse_signed_request(signed_request, settings.instagram_client_secret)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    user_id = payload.get("user_id")
    if not user_id:
        raise HTTPException(status_code=400, detail="signed_request is missing user_id")
    return str(user_id)


@router.post("/deauthorize", status_code=204)
def deauthorize(signed_request: str = Form(...), db: Session = Depends(get_db)):
    """The user removed the app. Drop the tokens but keep their synced posts —
    removing an app is not the same as asking for erasure."""
    ig_user_id = _instagram_user_id(signed_request)
    connections = db.query(PlatformConnection).filter_by(
        platform="instagram", platform_user_id=ig_user_id
    ).all()
    for conn in connections:
        conn.access_token = None
        conn.refresh_token = None
        conn.token_expires_at = None
        conn.status = "error"
    db.commit()


@router.post("/data-deletion")
def data_deletion(signed_request: str = Form(...), db: Session = Depends(get_db)):
    """The user asked Meta to delete their data. Remove the connection and every
    post we synced from Instagram, then hand back a status URL as Meta requires."""
    ig_user_id = _instagram_user_id(signed_request)

    connections = db.query(PlatformConnection).filter_by(
        platform="instagram", platform_user_id=ig_user_id
    ).all()
    for conn in connections:
        db.query(Post).filter_by(user_id=conn.user_id, platform="instagram").delete(
            synchronize_session=False
        )
        db.delete(conn)
    db.commit()

    confirmation_code = uuid.uuid4().hex
    return {
        "url": f"{settings.app_url}/data-deletion?code={confirmation_code}",
        "confirmation_code": confirmation_code,
    }
