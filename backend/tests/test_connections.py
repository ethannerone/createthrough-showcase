import pytest
import json
from unittest.mock import patch, MagicMock
from models import User, Tier
from models.connection import PlatformConnection


def get_auth_header(client, email="free@createthrough.com", password="password123"):
    res = client.post("/auth/session", json={"provider": "credentials", "email": email, "password": password})
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_youtube_init_returns_auth_url(client, free_user):
    headers = get_auth_header(client)
    res = client.get("/connect/youtube/init", headers=headers)
    assert res.status_code == 200
    assert "auth_url" in res.json()
    assert "accounts.google.com" in res.json()["auth_url"]


def test_instagram_init_returns_auth_url(client, free_user):
    headers = get_auth_header(client)
    res = client.get("/connect/instagram/init", headers=headers)
    assert res.status_code == 200
    assert "auth_url" in res.json()
    assert "instagram.com" in res.json()["auth_url"]


def test_youtube_callback_creates_connection(client, free_user, db):
    from services.oauth_state import create_state
    state = create_state(free_user.id)

    yt_token_resp = {"access_token": "ya29.real-token", "refresh_token": "1//refresh", "expires_in": 3600, "token_type": "Bearer"}
    yt_channel_resp = {"items": [{"id": "UC_channel_id", "snippet": {"title": "Ethan's Channel"}}]}

    with patch("routers.connections.httpx") as mock_httpx, \
         patch("routers.connections.settings") as mock_settings:
        mock_settings.youtube_client_id = "yt_client"
        mock_settings.youtube_client_secret = "yt_secret"
        mock_settings.api_url = "http://localhost:8000"
        mock_settings.app_url = "http://localhost:3000"

        token_resp = MagicMock()
        token_resp.status_code = 200
        token_resp.json.return_value = yt_token_resp
        token_resp.raise_for_status = MagicMock()

        channel_resp = MagicMock()
        channel_resp.status_code = 200
        channel_resp.json.return_value = yt_channel_resp
        channel_resp.raise_for_status = MagicMock()

        mock_httpx.post.return_value = token_resp
        mock_httpx.get.return_value = channel_resp

        res = client.get(f"/connect/youtube/callback?code=auth_code&state={state}", follow_redirects=False)

    assert res.status_code == 307
    assert "connected=youtube" in res.headers["location"]

    conn = db.query(PlatformConnection).filter_by(user_id=free_user.id, platform="youtube").first()
    assert conn is not None
    assert conn.platform_username == "Ethan's Channel"
    assert conn.status == "active"


def test_get_connections_returns_list(client, free_user, db):
    conn = PlatformConnection(user_id=free_user.id, platform="youtube", platform_username="My Channel")
    db.add(conn)
    db.commit()

    headers = get_auth_header(client)
    res = client.get("/connections", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert isinstance(data, list)
    yt = next((c for c in data if c["platform"] == "youtube"), None)
    assert yt is not None
    assert yt["platform_username"] == "My Channel"
    assert yt["post_count"] == 0


def test_delete_connection_removes_row(client, free_user, db):
    conn = PlatformConnection(user_id=free_user.id, platform="youtube")
    db.add(conn)
    db.commit()

    headers = get_auth_header(client)
    res = client.delete("/connect/youtube", headers=headers)
    assert res.status_code == 204

    remaining = db.query(PlatformConnection).filter_by(user_id=free_user.id, platform="youtube").first()
    assert remaining is None


# ── LinkedIn OAuth ────────────────────────────────────────────────────────────

def test_linkedin_init_returns_auth_url(client, free_user):
    headers = get_auth_header(client)
    res = client.get("/connect/linkedin/init", headers=headers)
    assert res.status_code == 200
    url = res.json()["auth_url"]
    assert url.startswith("https://www.linkedin.com/oauth/v2/authorization?")
    assert "w_member_social" in url
    assert "state=" in url


def _linkedin_mocks(mock_httpx, expires_in=5184000, with_name=True):
    token_resp = MagicMock()
    token_resp.is_success = True
    token_resp.json.return_value = {"access_token": "li-access", "expires_in": expires_in}
    info_resp = MagicMock()
    info_resp.is_success = True
    info = {"sub": "AbC123xyz"}
    if with_name:
        info["name"] = "Ethan N"
    info_resp.json.return_value = info
    mock_httpx.post.return_value = token_resp
    mock_httpx.get.return_value = info_resp


def test_linkedin_callback_creates_connection(client, free_user, db):
    from services.oauth_state import create_state
    from services.crypto import decrypt
    state = create_state(free_user.id)

    with patch("routers.connections.httpx") as mock_httpx, \
         patch("routers.connections.settings") as mock_settings:
        mock_settings.linkedin_client_id = "li_client"
        mock_settings.linkedin_client_secret = "li_secret"
        mock_settings.api_url = "http://localhost:8000"
        mock_settings.app_url = "http://localhost:3000"
        _linkedin_mocks(mock_httpx)

        res = client.get(f"/connect/linkedin/callback?code=auth_code&state={state}", follow_redirects=False)

    assert res.status_code == 307
    assert "connected=linkedin" in res.headers["location"]
    conn = db.query(PlatformConnection).filter_by(user_id=free_user.id, platform="linkedin").first()
    assert conn is not None
    assert conn.platform_user_id == "AbC123xyz"
    assert conn.platform_username == "Ethan N"
    assert decrypt(conn.access_token) == "li-access"
    assert conn.refresh_token is None
    assert conn.token_expires_at is not None


def test_linkedin_callback_upgrades_manual_row(client, free_user, db):
    """A token-less row created by manual/CSV import gains OAuth credentials in place."""
    from services.oauth_state import create_state
    db.add(PlatformConnection(user_id=free_user.id, platform="linkedin"))
    db.commit()
    state = create_state(free_user.id)

    with patch("routers.connections.httpx") as mock_httpx, \
         patch("routers.connections.settings") as mock_settings:
        mock_settings.linkedin_client_id = "li_client"
        mock_settings.linkedin_client_secret = "li_secret"
        mock_settings.api_url = "http://localhost:8000"
        mock_settings.app_url = "http://localhost:3000"
        _linkedin_mocks(mock_httpx)
        res = client.get(f"/connect/linkedin/callback?code=auth_code&state={state}", follow_redirects=False)

    assert res.status_code == 307
    rows = db.query(PlatformConnection).filter_by(user_id=free_user.id, platform="linkedin").all()
    assert len(rows) == 1
    assert rows[0].platform_user_id == "AbC123xyz"
    assert rows[0].access_token is not None


def test_linkedin_callback_user_denied_redirects_home(client, free_user):
    from services.oauth_state import create_state
    state = create_state(free_user.id)
    with patch("routers.connections.settings") as mock_settings:
        mock_settings.app_url = "http://localhost:3000"
        res = client.get(
            f"/connect/linkedin/callback?error=user_cancelled_authorize&state={state}",
            follow_redirects=False,
        )
    assert res.status_code == 307
    assert "error=linkedin_denied" in res.headers["location"]


def test_linkedin_callback_bad_state(client, free_user):
    res = client.get("/connect/linkedin/callback?code=x&state=garbage", follow_redirects=False)
    assert res.status_code == 400


def test_connections_list_reports_can_publish(client, free_user, db):
    from services.crypto import encrypt
    headers = get_auth_header(client)
    db.add(PlatformConnection(user_id=free_user.id, platform="linkedin"))  # manual-only
    db.add(PlatformConnection(
        user_id=free_user.id, platform="youtube",
        access_token=encrypt("t"), platform_user_id="UC1", platform_username="chan",
    ))
    db.commit()
    res = client.get("/connections", headers=headers)
    assert res.status_code == 200
    by_platform = {c["platform"]: c for c in res.json()}
    assert by_platform["linkedin"]["can_publish"] is False
    assert by_platform["youtube"]["can_publish"] is True


def test_linkedin_disconnect_keeps_posts_and_row(client, free_user, db):
    from datetime import datetime, timezone
    from services.crypto import encrypt
    from models.post import Post
    headers = get_auth_header(client)
    db.add(PlatformConnection(
        user_id=free_user.id, platform="linkedin",
        access_token=encrypt("t"), platform_user_id="m1", platform_username="Ethan",
    ))
    db.add(Post(
        user_id=free_user.id, platform="linkedin", post_type="text",
        content="hello", published_at=datetime.now(tz=timezone.utc),
    ))
    db.commit()

    res = client.delete("/connect/linkedin", headers=headers)
    assert res.status_code == 204
    conn = db.query(PlatformConnection).filter_by(user_id=free_user.id, platform="linkedin").first()
    assert conn is not None
    assert conn.access_token is None and conn.platform_user_id is None
    assert db.query(Post).filter_by(user_id=free_user.id, platform="linkedin").count() == 1
