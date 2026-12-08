import httpx

from config import settings

from models.scheduled_post import ScheduledPost
from models.connection import PlatformConnection
from publishers.types import PublishError
from services.crypto import decrypt

IG_GRAPH = f"https://graph.instagram.com/{settings.instagram_api_version}"


class InstagramPublisher:
    def publish(self, post: ScheduledPost, connection: PlatformConnection, db=None) -> str:
        if not post.media_url:
            raise PublishError(
                "Instagram posts require an image URL (media_url). Add an image to this post.",
                retryable=False,
            )

        token = decrypt(connection.access_token)
        ig_user_id = connection.platform_user_id

        # Step 1: create media container
        try:
            resp1 = httpx.post(
                f"{IG_GRAPH}/{ig_user_id}/media",
                params={
                    "image_url": post.media_url,
                    "caption": post.body,
                    "access_token": token,
                },
                timeout=30,
            )
            resp1.raise_for_status()
        except httpx.HTTPStatusError as e:
            retryable = e.response.status_code >= 500
            raise PublishError(
                f"Instagram media creation failed ({e.response.status_code}): {e.response.text[:200]}",
                retryable=retryable,
            )

        creation_id = resp1.json().get("id")
        if not creation_id:
            raise PublishError("Instagram returned no creation_id", retryable=False)

        # Step 2: publish the container
        try:
            resp2 = httpx.post(
                f"{IG_GRAPH}/{ig_user_id}/media_publish",
                params={"creation_id": creation_id, "access_token": token},
                timeout=30,
            )
            resp2.raise_for_status()
        except httpx.HTTPStatusError as e:
            retryable = e.response.status_code >= 500
            raise PublishError(
                f"Instagram publish failed ({e.response.status_code}): {e.response.text[:200]}",
                retryable=retryable,
            )

        return resp2.json()["id"]
