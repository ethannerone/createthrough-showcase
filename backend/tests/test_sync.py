import pytest
from datetime import datetime, timezone
from unittest.mock import patch, MagicMock
from models import User, Tier
from models.connection import PlatformConnection
from models.post import Post
from connectors.types import NormalizedPost


FIXTURE_POSTS = [
    NormalizedPost(
        platform_post_id="vid1",
        title="Video 1",
        content="Description",
        post_type="video",
        published_at=datetime(2026, 1, 15, 10, 0, tzinfo=timezone.utc),
        url="https://youtube.com/watch?v=vid1",
        thumbnail_url=None,
    )
]


def test_sync_platform_upserts_posts(db, free_user):
    conn = PlatformConnection(user_id=free_user.id, platform="youtube", access_token="enc")
    db.add(conn)
    db.commit()

    with patch("tasks.sync.get_connector") as mock_get, \
         patch("tasks.sync.SessionLocal", return_value=db):
        mock_connector = MagicMock()
        mock_connector.refresh_token_if_needed.return_value = conn
        mock_connector.fetch_posts.return_value = FIXTURE_POSTS
        mock_get.return_value = mock_connector

        from tasks.sync import _sync_platform
        _sync_platform(free_user.id, "youtube", db)

    posts = db.query(Post).filter_by(user_id=free_user.id, platform="youtube").all()
    assert len(posts) == 1
    assert posts[0].platform_post_id == "vid1"


def test_sync_platform_idempotent(db, free_user):
    """Running sync twice doesn't duplicate posts."""
    conn = PlatformConnection(user_id=free_user.id, platform="youtube", access_token="enc")
    db.add(conn)
    db.commit()

    with patch("tasks.sync.get_connector") as mock_get, \
         patch("tasks.sync.SessionLocal", return_value=db):
        mock_connector = MagicMock()
        mock_connector.refresh_token_if_needed.return_value = conn
        mock_connector.fetch_posts.return_value = FIXTURE_POSTS
        mock_get.return_value = mock_connector

        from tasks.sync import _sync_platform
        _sync_platform(free_user.id, "youtube", db)
        _sync_platform(free_user.id, "youtube", db)

    posts = db.query(Post).filter_by(user_id=free_user.id, platform="youtube").all()
    assert len(posts) == 1


def test_sync_marks_connection_error_on_token_revoked(db, free_user):
    conn = PlatformConnection(user_id=free_user.id, platform="youtube", access_token="enc")
    db.add(conn)
    db.commit()

    with patch("tasks.sync.get_connector") as mock_get, \
         patch("tasks.sync.SessionLocal", return_value=db), \
         patch("tasks.sync.send_platform_reconnect_email"):
        mock_connector = MagicMock()
        from connectors.youtube import TokenRevokedError
        mock_connector.refresh_token_if_needed.side_effect = TokenRevokedError("revoked")
        mock_get.return_value = mock_connector

        from tasks.sync import _sync_platform
        _sync_platform(free_user.id, "youtube", db)

    db.refresh(conn)
    assert conn.status == "error"


def test_sync_router_returns_202(client, free_user, db):
    conn = PlatformConnection(user_id=free_user.id, platform="youtube", access_token="enc")
    db.add(conn)
    db.commit()

    res = client.post("/auth/session", json={"provider": "credentials", "email": "free@createthrough.com", "password": "password123"})
    headers = {"Authorization": f"Bearer {res.json()['access_token']}"}

    with patch("routers.sync.sync_platform_task") as mock_task:
        mock_task.delay = MagicMock()
        res = client.post("/sync/youtube", headers=headers)

    assert res.status_code == 202


def test_sync_platform_updates_engagement_on_existing_post(db, free_user):
    """Re-syncing updates engagement fields on existing posts."""
    from models.post import Post
    from connectors.types import NormalizedPost
    from datetime import datetime, timezone

    conn = PlatformConnection(user_id=free_user.id, platform="youtube", access_token="enc")
    db.add(conn)
    db.commit()

    existing_post = Post(
        user_id=free_user.id,
        platform="youtube",
        platform_post_id="vid1",
        post_type="video",
        published_at=datetime(2026, 1, 15, tzinfo=timezone.utc),
    )
    db.add(existing_post)
    db.commit()

    updated_fixture = [NormalizedPost(
        platform_post_id="vid1",
        title="Video 1",
        content="Desc",
        post_type="video",
        published_at=datetime(2026, 1, 15, tzinfo=timezone.utc),
        url="https://youtube.com/watch?v=vid1",
        thumbnail_url=None,
        view_count=5000,
        like_count=120,
        comment_count=15,
    )]

    with patch("tasks.sync.get_connector") as mock_get, \
         patch("tasks.sync.SessionLocal", return_value=db):
        mock_connector = MagicMock()
        mock_connector.refresh_token_if_needed.return_value = conn
        mock_connector.fetch_posts.return_value = updated_fixture
        mock_get.return_value = mock_connector

        from tasks.sync import _sync_platform
        _sync_platform(free_user.id, "youtube", db)

    db.refresh(existing_post)
    assert existing_post.view_count == 5000
    assert existing_post.like_count == 120
    assert existing_post.comment_count == 15
