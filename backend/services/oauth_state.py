import base64
import hashlib
import hmac
import json
import secrets
import time

from config import settings


def create_state(user_id: str) -> str:
    """Return HMAC-signed state string containing user_id."""
    payload = json.dumps({
        "user_id": user_id,
        "nonce": secrets.token_urlsafe(16),
        "ts": int(time.time()),
    })
    encoded = base64.urlsafe_b64encode(payload.encode()).decode()
    sig = hmac.new(settings.state_signing_secret.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    return f"{encoded}.{sig}"


def verify_state(state: str, max_age: int = 600) -> str:
    """Return user_id. Raise ValueError if state is invalid or expired."""
    try:
        encoded, sig = state.rsplit(".", 1)
    except ValueError:
        raise ValueError("Malformed state parameter")

    expected = hmac.new(settings.state_signing_secret.encode(), encoded.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        raise ValueError("Invalid state signature")

    info = json.loads(base64.urlsafe_b64decode(encoded.encode()).decode())
    if int(time.time()) - info["ts"] >= max_age:
        raise ValueError("State expired")
    return info["user_id"]
