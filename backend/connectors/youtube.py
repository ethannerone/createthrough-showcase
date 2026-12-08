import httpx
from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from connectors.types import NormalizedPost, TokenRevokedError, get_fetch_params
from models.connection import PlatformConnection
from services.crypto import decrypt, encrypt

YT_API = "https://www.googleapis.com/youtube/v3"


def refresh_token_if_needed(conn: PlatformConnection, db: Session) -> PlatformConnection:
    if conn.access_token is None:
        raise TokenRevokedError("YouTube access_token is None")
    if conn.token_expires_at is None:
        return conn
    if conn.token_expires_at > datetime.now(tz=timezone.utc) + timedelta(minutes=5):
        return conn

    from config import settings
    resp = httpx.post("https://oauth2.googleapis.com/token", data={
        "client_id": settings.youtube_client_id,
        "client_secret": settings.youtube_client_secret,
        "refresh_token": decrypt(conn.refresh_token),
        "grant_type": "refresh_token",
    }, timeout=30)
    if resp.status_code in (400, 401):
        raise TokenRevokedError("YouTube refresh token revoked")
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

    headers = {"Authorization": f"Bearer {decrypt(conn.access_token)}"}

    ch_resp = httpx.get(f"{YT_API}/channels", params={"part": "contentDetails", "mine": "true"}, headers=headers, timeout=30)
    if ch_resp.status_code == 401:
        raise TokenRevokedError("YouTube access token revoked")
    ch_resp.raise_for_status()
    items = ch_resp.json().get("items", [])
    if not items:
        return []
    playlist_id = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]

    posts: list[NormalizedPost] = []
    page_token = None

    while True:
        params: dict = {"part": "snippet", "playlistId": playlist_id, "maxResults": min(limit or 50, 50)}
        if page_token:
            params["pageToken"] = page_token

        pl_resp = httpx.get(f"{YT_API}/playlistItems", params=params, headers=headers, timeout=30)
        if pl_resp.status_code == 401:
            raise TokenRevokedError("YouTube access token revoked during pagination")
        pl_resp.raise_for_status()
        data = pl_resp.json()

        for item in data.get("items", []):
            s = item["snippet"]
            pub = datetime.fromisoformat(s["publishedAt"].replace("Z", "+00:00"))
            if after_date and pub < after_date:
                return _enrich_with_stats(posts, headers)
            posts.append(NormalizedPost(
                platform_post_id=s["resourceId"]["videoId"],
                title=s.get("title"),
                content=s.get("description"),
                post_type="video",
                published_at=pub,
                url=f"https://www.youtube.com/watch?v={s['resourceId']['videoId']}",
                thumbnail_url=s.get("thumbnails", {}).get("medium", {}).get("url"),
            ))
            if limit and len(posts) >= limit:
                return _enrich_with_stats(posts, headers)

        page_token = data.get("nextPageToken")
        if not page_token:
            break

    return _enrich_with_stats(posts, headers)


def _enrich_with_stats(posts: list[NormalizedPost], headers: dict) -> list[NormalizedPost]:
    """Fetch video statistics in batches of 50 and attach to posts."""
    if not posts:
        return posts

    video_ids = [p.platform_post_id for p in posts if p.platform_post_id]
    stats_map: dict[str, dict] = {}

    for i in range(0, len(video_ids), 50):
        batch = video_ids[i:i + 50]
        resp = httpx.get(
            f"{YT_API}/videos",
            params={"part": "statistics", "id": ",".join(batch)},
            headers=headers,
            timeout=30,
        )
        if not resp.is_success:
            break
        for item in resp.json().get("items", []):
            s = item.get("statistics", {})
            stats_map[item["id"]] = {
                "view_count": int(s.get("viewCount", 0)) if s.get("viewCount") else None,
                "like_count": int(s.get("likeCount", 0)) if s.get("likeCount") else None,
                "comment_count": int(s.get("commentCount", 0)) if s.get("commentCount") else None,
            }

    for post in posts:
        if post.platform_post_id in stats_map:
            st = stats_map[post.platform_post_id]
            post.view_count = st["view_count"]
            post.like_count = st["like_count"]
            post.comment_count = st["comment_count"]

    return posts
