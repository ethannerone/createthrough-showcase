import httpx
from datetime import datetime, timezone, timedelta
from sqlalchemy.orm import Session

from models.scheduled_post import ScheduledPost
from models.connection import PlatformConnection
from publishers.types import PublishError
from services.crypto import decrypt, encrypt

LI_UGC_URL = "https://api.linkedin.com/v2/ugcPosts"
LI_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"


def _refresh_if_needed(conn: PlatformConnection, db: Session | None = None) -> str:
    """Returns the decrypted access token.

    Refreshes first if expiring within 5 minutes *and* a refresh token exists.
    Self-serve LinkedIn apps are not issued refresh tokens (only approved
    partners are), so the common case on expiry is a non-retryable error that
    tells the user to reconnect; the row is flagged so the UI shows it.
    """
    if not conn.access_token or not conn.platform_user_id:
        raise PublishError(
            "LinkedIn account is not connected for publishing — connect it under Connections",
            retryable=False,
        )
    expires_at = conn.token_expires_at
    expiring = expires_at and expires_at.replace(tzinfo=timezone.utc) < datetime.now(tz=timezone.utc) + timedelta(minutes=5)
    if not expiring:
        return decrypt(conn.access_token)

    if not conn.refresh_token:
        conn.status = "error"
        if db:
            db.commit()
        raise PublishError("LinkedIn access token expired — reconnect your account", retryable=False)

    from config import settings
    resp = httpx.post(LI_TOKEN_URL, data={
        "grant_type": "refresh_token",
        "refresh_token": decrypt(conn.refresh_token),
        "client_id": settings.linkedin_client_id,
        "client_secret": settings.linkedin_client_secret,
    }, timeout=15)
    if resp.status_code != 200:
        conn.status = "error"
        if db:
            db.commit()
        raise PublishError("LinkedIn token refresh failed — reconnect your account", retryable=False)
    data = resp.json()
    conn.access_token = encrypt(data["access_token"])
    if data.get("expires_in"):
        conn.token_expires_at = datetime.now(tz=timezone.utc) + timedelta(seconds=data["expires_in"])
    if db:
        db.commit()
    return data["access_token"]


class LinkedInPublisher:
    def publish(self, post: ScheduledPost, connection: PlatformConnection, db: Session | None = None) -> str:
        token = _refresh_if_needed(connection, db)

        payload = {
            "author": f"urn:li:person:{connection.platform_user_id}",
            "lifecycleState": "PUBLISHED",
            "specificContent": {
                "com.linkedin.ugc.ShareContent": {
                    "shareCommentary": {"text": post.body},
                    "shareMediaCategory": "NONE",
                }
            },
            "visibility": {"com.linkedin.ugc.MemberNetworkVisibility": "PUBLIC"},
        }

        try:
            resp = httpx.post(
                LI_UGC_URL,
                json=payload,
                headers={
                    "Authorization": f"Bearer {token}",
                    "Content-Type": "application/json",
                    "X-Restli-Protocol-Version": "2.0.0",
                },
                timeout=30,
            )
            resp.raise_for_status()
        except httpx.HTTPStatusError as e:
            retryable = e.response.status_code >= 500
            raise PublishError(
                f"LinkedIn publish failed ({e.response.status_code}): {e.response.text[:200]}",
                retryable=retryable,
            )

        post_id = resp.headers.get("x-restli-id") or resp.json().get("id", "")
        if not post_id:
            raise PublishError("LinkedIn returned no post ID", retryable=False)
        return post_id
