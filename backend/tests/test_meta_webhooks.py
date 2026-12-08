import os
os.environ["TESTING"] = "1"

import base64
import hashlib
import hmac
import json

from unittest.mock import patch

from models.connection import PlatformConnection
from models.post import Post

APP_SECRET = "test-instagram-secret"


def _b64(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def make_signed_request(payload: dict, secret: str = APP_SECRET) -> str:
    encoded_payload = _b64(json.dumps(payload).encode())
    sig = hmac.new(secret.encode(), encoded_payload.encode(), hashlib.sha256).digest()
    return f"{_b64(sig)}.{encoded_payload}"


def _add_connection(db, user_id, ig_user_id="ig-123"):
    db.add(PlatformConnection(
        user_id=user_id, platform="instagram", access_token="enc",
        platform_user_id=ig_user_id, status="active",
    ))
    db.commit()


def test_deauthorize_revokes_tokens_but_keeps_posts(client, free_user, db):
    from datetime import datetime, timezone
    _add_connection(db, free_user.id)
    db.add(Post(user_id=free_user.id, platform="instagram", post_type="image",
                content="pic", published_at=datetime.now(tz=timezone.utc)))
    db.commit()

    signed = make_signed_request({"user_id": "ig-123"})
    with patch("routers.meta.settings") as mock_settings:
        mock_settings.instagram_client_secret = APP_SECRET
        res = client.post("/webhooks/meta/deauthorize", data={"signed_request": signed})

    assert res.status_code == 204
    conn = db.query(PlatformConnection).filter_by(user_id=free_user.id, platform="instagram").first()
    assert conn is not None
    assert conn.access_token is None
    assert conn.status == "error"
    # Removing the app is not an erasure request.
    assert db.query(Post).filter_by(user_id=free_user.id, platform="instagram").count() == 1


def test_data_deletion_removes_connection_and_posts(client, free_user, db):
    from datetime import datetime, timezone
    _add_connection(db, free_user.id)
    db.add(Post(user_id=free_user.id, platform="instagram", post_type="image",
                content="pic", published_at=datetime.now(tz=timezone.utc)))
    db.add(Post(user_id=free_user.id, platform="linkedin", post_type="text",
                content="post", published_at=datetime.now(tz=timezone.utc)))
    db.commit()

    signed = make_signed_request({"user_id": "ig-123"})
    with patch("routers.meta.settings") as mock_settings:
        mock_settings.instagram_client_secret = APP_SECRET
        mock_settings.app_url = "https://createthrough.com"
        res = client.post("/webhooks/meta/data-deletion", data={"signed_request": signed})

    assert res.status_code == 200
    body = res.json()
    assert body["confirmation_code"]
    assert body["url"].startswith("https://createthrough.com/data-deletion?code=")

    assert db.query(PlatformConnection).filter_by(user_id=free_user.id, platform="instagram").count() == 0
    assert db.query(Post).filter_by(user_id=free_user.id, platform="instagram").count() == 0
    # Other platforms are untouched.
    assert db.query(Post).filter_by(user_id=free_user.id, platform="linkedin").count() == 1


def test_forged_signature_is_rejected(client, free_user, db):
    _add_connection(db, free_user.id)
    forged = make_signed_request({"user_id": "ig-123"}, secret="wrong-secret")

    with patch("routers.meta.settings") as mock_settings:
        mock_settings.instagram_client_secret = APP_SECRET
        res = client.post("/webhooks/meta/data-deletion", data={"signed_request": forged})

    assert res.status_code == 400
    # Nothing was deleted.
    assert db.query(PlatformConnection).filter_by(user_id=free_user.id).count() == 1


def test_malformed_signed_request_is_rejected(client, free_user):
    with patch("routers.meta.settings") as mock_settings:
        mock_settings.instagram_client_secret = APP_SECRET
        res = client.post("/webhooks/meta/data-deletion", data={"signed_request": "garbage"})
    assert res.status_code == 400


def test_signed_request_without_user_id_is_rejected(client, free_user):
    signed = make_signed_request({"algorithm": "HMAC-SHA256"})
    with patch("routers.meta.settings") as mock_settings:
        mock_settings.instagram_client_secret = APP_SECRET
        res = client.post("/webhooks/meta/deauthorize", data={"signed_request": signed})
    assert res.status_code == 400
