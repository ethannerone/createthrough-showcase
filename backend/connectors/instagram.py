import httpx

from config import settings
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from connectors.types import NormalizedPost, TokenRevokedError, get_fetch_params
from models.connection import PlatformConnection
from services.crypto import decrypt, encrypt

IG_API = f"https://graph.instagram.com/{settings.instagram_api_version}"


def refresh_token_if_needed(conn: PlatformConnection, db: Session) -> PlatformConnection:
    if conn.access_token is None:
        raise TokenRevokedError("Instagram access_token is None")
    if conn.token_expires_at is None:
        return conn
    if conn.token_expires_at > datetime.now(tz=timezone.utc) + timedelta(days=7):
        return conn

    access_token = decrypt(conn.access_token)
    resp = httpx.get(f"{IG_API}/refresh_access_token", params={
        "grant_type": "ig_refresh_token",
        "access_token": access_token,
    }, timeout=30)
    if resp.status_code in (400, 401):
        raise TokenRevokedError("Instagram token revoked")
    resp.raise_for_status()
    data = resp.json()
    conn.access_token = encrypt(data["access_token"])
    conn.token_expires_at = datetime.now(tz=timezone.utc) + timedelta(seconds=data["expires_in"])
    db.commit()
    db.refresh(conn)
    return conn


def fetch_posts(conn: PlatformConnection, db: Session) -> list[NormalizedPost]:
    conn = refresh_token_if_needed(conn, db)

    from models import User
    user = db.query(User).filter_by(id=conn.user_id).first()
    limit, after_date = get_fetch_params(user)

    access_token = decrypt(conn.access_token)
    posts: list[NormalizedPost] = []
    url = f"{IG_API}/{conn.platform_user_id}/media"
    params: dict = {
        "fields": "id,caption,media_type,media_product_type,timestamp,permalink,thumbnail_url,like_count,comments_count",
        "access_token": access_token,
        "limit": min(limit or 25, 25),
    }

    while True:
        resp = httpx.get(url, params=params, timeout=30)
        if resp.status_code == 401:
            raise TokenRevokedError("Instagram token revoked")
        resp.raise_for_status()
        data = resp.json()

        for item in data.get("data", []):
            raw_ts = item["timestamp"].replace("+0000", "+00:00")
            pub = datetime.fromisoformat(raw_ts)
            if after_date and pub < after_date:
                return posts

            media_type = item.get("media_type", "IMAGE")
            product_type = item.get("media_product_type", "")
            if media_type == "CAROUSEL_ALBUM":
                post_type = "carousel"
            elif media_type == "VIDEO" and product_type == "REELS":
                post_type = "reel"
            elif media_type == "VIDEO":
                post_type = "video"
            else:
                post_type = "image"

            like_count = item.get("like_count")
            comments_count = item.get("comments_count")

            posts.append(NormalizedPost(
                platform_post_id=item["id"],
                title=None,
                content=item.get("caption"),
                post_type=post_type,
                published_at=pub,
                url=item.get("permalink"),
                thumbnail_url=item.get("thumbnail_url"),
                like_count=int(like_count) if like_count is not None else None,
                comment_count=int(comments_count) if comments_count is not None else None,
            ))
            if limit and len(posts) >= limit:
                return posts

        next_url = data.get("paging", {}).get("next")
        if not next_url:
            break
        url = next_url
        params = {}

    return posts
