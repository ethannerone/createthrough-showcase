import httpx
from datetime import datetime, timezone, timedelta

from models.scheduled_post import ScheduledPost
from models.connection import PlatformConnection
from publishers.types import PublishError
from services.crypto import decrypt

YT_API = "https://www.googleapis.com/youtube/v3"
YT_TOKEN_URL = "https://oauth2.googleapis.com/token"


def _get_token(conn: PlatformConnection) -> str:
    """Returns fresh access token, refreshing via Google if needed."""
    expires_at = conn.token_expires_at
    if expires_at and expires_at.replace(tzinfo=timezone.utc) < datetime.now(tz=timezone.utc) + timedelta(minutes=5):
        from config import settings
        resp = httpx.post(YT_TOKEN_URL, data={
            "client_id": settings.youtube_client_id,
            "client_secret": settings.youtube_client_secret,
            "refresh_token": decrypt(conn.refresh_token),
            "grant_type": "refresh_token",
        }, timeout=15)
        if resp.status_code != 200:
            raise PublishError("YouTube token refresh failed — reconnect your account", retryable=False)
        return resp.json()["access_token"]
    return decrypt(conn.access_token)


class YouTubePublisher:
    def publish(self, post: ScheduledPost, connection: PlatformConnection, db=None) -> str:
        # YouTube v1 only supports editing existing video descriptions, not uploading new videos.
        if not getattr(post, "platform_post_id", None):
            raise PublishError(
                "YouTube scheduling requires an existing video ID — upload the video first, then schedule the description update.",
                retryable=False,
            )

        token = _get_token(connection)

        try:
            resp = httpx.put(
                f"{YT_API}/videos",
                params={"part": "snippet"},
                json={
                    "id": post.platform_post_id,
                    "snippet": {
                        "title": post.title or "",
                        "description": post.body,
                        "categoryId": "22",
                    },
                },
                headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                timeout=30,
            )
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            retryable = e.response.status_code >= 500
            raise PublishError(
                f"YouTube update failed ({e.response.status_code}): {e.response.text[:200]}",
                retryable=retryable,
            )

        return resp.json()["id"]
