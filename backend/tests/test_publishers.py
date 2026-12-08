import os
os.environ["TESTING"] = "1"

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta
from models.scheduled_post import ScheduledPost, PostType, ScheduledPostStatus
from models.connection import PlatformConnection
from publishers.types import PublishError, Publisher
from services.crypto import encrypt


def test_publish_error_is_exception():
    err = PublishError("token expired")
    assert str(err) == "token expired"
    assert isinstance(err, Exception)


def test_publish_error_retryable():
    err = PublishError("rate limit", retryable=True)
    assert err.retryable is True

    err2 = PublishError("bad body", retryable=False)
    assert err2.retryable is False


def _make_linkedin_post(body: str = "Hello LinkedIn") -> ScheduledPost:
    sp = MagicMock(spec=ScheduledPost)
    sp.id = "sp-1"
    sp.platform = "linkedin"
    sp.post_type = PostType.text
    sp.body = body
    sp.title = None
    sp.media_url = None
    sp.scheduled_for = datetime.now(tz=timezone.utc)
    return sp


def _make_linkedin_conn(user_id: str = "u-1") -> PlatformConnection:
    conn = MagicMock(spec=PlatformConnection)
    conn.user_id = user_id
    conn.platform = "linkedin"
    conn.platform_user_id = "abc123"
    conn.access_token = encrypt("fake-token")
    conn.refresh_token = encrypt("fake-refresh")
    conn.token_expires_at = datetime.now(tz=timezone.utc) + timedelta(days=30)
    return conn


def test_linkedin_publish_success():
    from publishers.linkedin import LinkedInPublisher
    post = _make_linkedin_post()
    conn = _make_linkedin_conn()

    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_response.headers = {"x-restli-id": "urn:li:share:99999"}
    mock_response.raise_for_status = MagicMock()

    with patch("publishers.linkedin.httpx.post", return_value=mock_response):
        publisher = LinkedInPublisher()
        result = publisher.publish(post, conn)

    assert result == "urn:li:share:99999"


def test_linkedin_publish_403_raises_non_retryable():
    from publishers.linkedin import LinkedInPublisher
    import httpx

    post = _make_linkedin_post()
    conn = _make_linkedin_conn()

    mock_response = MagicMock()
    mock_response.status_code = 403
    mock_response.text = '{"message":"Missing scope"}'
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "403", request=MagicMock(), response=mock_response
    )

    with patch("publishers.linkedin.httpx.post", return_value=mock_response):
        publisher = LinkedInPublisher()
        with pytest.raises(PublishError) as exc_info:
            publisher.publish(post, conn)

    assert exc_info.value.retryable is False
    assert "403" in str(exc_info.value) or "scope" in str(exc_info.value).lower()


def test_linkedin_publish_500_raises_retryable():
    from publishers.linkedin import LinkedInPublisher
    import httpx

    post = _make_linkedin_post()
    conn = _make_linkedin_conn()

    mock_response = MagicMock()
    mock_response.status_code = 500
    mock_response.text = "Internal Server Error"
    mock_response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "500", request=MagicMock(), response=mock_response
    )

    with patch("publishers.linkedin.httpx.post", return_value=mock_response):
        publisher = LinkedInPublisher()
        with pytest.raises(PublishError) as exc_info:
            publisher.publish(post, conn)

    assert exc_info.value.retryable is True


def _make_youtube_post(platform_post_id: str = "dQw4w9WgXcQ") -> ScheduledPost:
    sp = MagicMock(spec=ScheduledPost)
    sp.id = "sp-yt"
    sp.platform = "youtube"
    sp.post_type = PostType.video
    sp.title = "Updated title"
    sp.body = "Updated description"
    sp.media_url = None
    sp.platform_post_id = platform_post_id
    sp.scheduled_for = datetime.now(tz=timezone.utc)
    return sp


def _make_youtube_conn() -> PlatformConnection:
    conn = MagicMock(spec=PlatformConnection)
    conn.user_id = "u-yt"
    conn.platform = "youtube"
    conn.platform_user_id = "UCxxx"
    conn.access_token = encrypt("fake-yt-token")
    conn.refresh_token = encrypt("fake-yt-refresh")
    conn.token_expires_at = datetime.now(tz=timezone.utc) + timedelta(hours=1)
    return conn


def test_youtube_update_success():
    from publishers.youtube import YouTubePublisher

    post = _make_youtube_post()
    conn = _make_youtube_conn()

    mock_response = MagicMock()
    mock_response.status_code = 200
    mock_response.json.return_value = {"id": "dQw4w9WgXcQ"}
    mock_response.raise_for_status = MagicMock()

    with patch("publishers.youtube.httpx.put", return_value=mock_response):
        publisher = YouTubePublisher()
        result = publisher.publish(post, conn)

    assert result == "dQw4w9WgXcQ"


def test_youtube_no_video_id_raises():
    from publishers.youtube import YouTubePublisher

    post = _make_youtube_post(platform_post_id=None)
    conn = _make_youtube_conn()

    publisher = YouTubePublisher()
    with pytest.raises(PublishError) as exc_info:
        publisher.publish(post, conn)

    assert exc_info.value.retryable is False
    assert "video ID" in str(exc_info.value)


def _make_instagram_post() -> ScheduledPost:
    sp = MagicMock(spec=ScheduledPost)
    sp.id = "sp-ig"
    sp.platform = "instagram"
    sp.post_type = PostType.image
    sp.body = "Great caption #createthrough"
    sp.media_url = "https://example.com/photo.jpg"
    sp.title = None
    sp.scheduled_for = datetime.now(tz=timezone.utc)
    return sp


def _make_instagram_conn() -> PlatformConnection:
    conn = MagicMock(spec=PlatformConnection)
    conn.user_id = "u-ig"
    conn.platform = "instagram"
    conn.platform_user_id = "17841400000"
    conn.access_token = encrypt("fake-ig-token")
    conn.refresh_token = None
    conn.token_expires_at = None
    return conn


def test_instagram_publish_success():
    from publishers.instagram import InstagramPublisher

    post = _make_instagram_post()
    conn = _make_instagram_conn()

    container_response = MagicMock()
    container_response.status_code = 200
    container_response.json.return_value = {"id": "17896129349180500"}
    container_response.raise_for_status = MagicMock()

    publish_response = MagicMock()
    publish_response.status_code = 200
    publish_response.json.return_value = {"id": "17896129349180501"}
    publish_response.raise_for_status = MagicMock()

    with patch("publishers.instagram.httpx.post", side_effect=[container_response, publish_response]):
        publisher = InstagramPublisher()
        result = publisher.publish(post, conn)

    assert result == "17896129349180501"


def test_instagram_no_media_url_raises():
    from publishers.instagram import InstagramPublisher

    post = _make_instagram_post()
    post.media_url = None
    conn = _make_instagram_conn()

    publisher = InstagramPublisher()
    with pytest.raises(PublishError) as exc_info:
        publisher.publish(post, conn)

    assert exc_info.value.retryable is False
    assert "media_url" in str(exc_info.value).lower() or "image" in str(exc_info.value).lower()


def test_linkedin_expired_without_refresh_token_is_non_retryable():
    """Self-serve LinkedIn apps get no refresh token: expiry must surface as a
    reconnect error, flag the connection, and never call the token endpoint."""
    from publishers.linkedin import LinkedInPublisher
    from publishers.types import PublishError
    post = _make_linkedin_post()
    conn = _make_linkedin_conn()
    conn.refresh_token = None
    conn.token_expires_at = datetime.now(tz=timezone.utc) - timedelta(minutes=1)

    with patch("publishers.linkedin.httpx.post") as mock_post:
        with pytest.raises(PublishError) as exc:
            LinkedInPublisher().publish(post, conn)
    assert exc.value.retryable is False
    assert "reconnect" in str(exc.value).lower()
    assert conn.status == "error"
    mock_post.assert_not_called()


def test_linkedin_manual_only_connection_cannot_publish():
    from publishers.linkedin import LinkedInPublisher
    from publishers.types import PublishError
    post = _make_linkedin_post()
    conn = _make_linkedin_conn()
    conn.access_token = None
    conn.platform_user_id = None

    with pytest.raises(PublishError) as exc:
        LinkedInPublisher().publish(post, conn)
    assert exc.value.retryable is False


def test_linkedin_publish_sends_restli_header():
    from publishers.linkedin import LinkedInPublisher
    post = _make_linkedin_post()
    conn = _make_linkedin_conn()
    mock_response = MagicMock()
    mock_response.status_code = 201
    mock_response.headers = {"x-restli-id": "urn:li:share:1"}
    mock_response.raise_for_status = MagicMock()

    with patch("publishers.linkedin.httpx.post", return_value=mock_response) as mock_post:
        LinkedInPublisher().publish(post, conn)
    headers = mock_post.call_args.kwargs["headers"]
    assert headers["X-Restli-Protocol-Version"] == "2.0.0"
