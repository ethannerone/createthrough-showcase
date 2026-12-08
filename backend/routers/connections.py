import httpx
from datetime import datetime, timedelta, timezone
from typing import Annotated, Literal
from urllib.parse import urlencode

from fastapi import APIRouter, Depends, HTTPException, File, UploadFile
from sqlalchemy import func as sql_func
from sqlalchemy.exc import IntegrityError
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from models import User
from models.connection import PlatformConnection
from routers.users import get_current_user
from services.crypto import encrypt
from services.oauth_state import create_state, verify_state

router = APIRouter(tags=["connections"])

YT_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
YT_TOKEN_URL = "https://oauth2.googleapis.com/token"
YT_API = "https://www.googleapis.com/youtube/v3"

IG_AUTH_URL = "https://api.instagram.com/oauth/authorize"
IG_TOKEN_URL = "https://api.instagram.com/oauth/access_token"
IG_EXCHANGE_URL = "https://graph.instagram.com/access_token"

LI_AUTH_URL = "https://www.linkedin.com/oauth/v2/authorization"
LI_TOKEN_URL = "https://www.linkedin.com/oauth/v2/accessToken"
LI_USERINFO_URL = "https://api.linkedin.com/v2/userinfo"
# "Sign In with LinkedIn using OpenID Connect" + "Share on LinkedIn" products.
LI_SCOPES = "openid profile w_member_social"


class ConnectionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    platform: str
    status: str
    platform_username: str | None
    last_synced_at: datetime | None
    post_count: int
    # True when we hold OAuth credentials usable for publishing. LinkedIn rows
    # created by manual/CSV import have no token, so this is False for them.
    can_publish: bool = False
    token_expires_at: datetime | None = None


# ── OAuth init ────────────────────────────────────────────────────────────────

@router.get("/connect/youtube/init")
def youtube_init(current_user: Annotated[User, Depends(get_current_user)]):
    state = create_state(current_user.id)
    params = {
        "client_id": settings.youtube_client_id,
        "redirect_uri": f"{settings.api_url}/connect/youtube/callback",
        "response_type": "code",
        "scope": "https://www.googleapis.com/auth/youtube.readonly",
        "access_type": "offline",
        "prompt": "consent",
        "state": state,
    }
    return {"auth_url": f"{YT_AUTH_URL}?{urlencode(params)}"}


@router.get("/connect/instagram/init")
def instagram_init(current_user: Annotated[User, Depends(get_current_user)]):
    state = create_state(current_user.id)
    params = {
        "client_id": settings.instagram_client_id,
        "redirect_uri": f"{settings.api_url}/connect/instagram/callback",
        # Instagram API with Instagram Login. The older instagram_basic /
        # pages_show_list values were deprecated on 2025-01-27.
        "scope": "instagram_business_basic,instagram_business_content_publish",
        "response_type": "code",
        "state": state,
    }
    return {"auth_url": f"{IG_AUTH_URL}?{urlencode(params)}"}


@router.get("/connect/linkedin/init")
def linkedin_init(current_user: Annotated[User, Depends(get_current_user)]):
    state = create_state(current_user.id)
    params = {
        "response_type": "code",
        "client_id": settings.linkedin_client_id,
        "redirect_uri": f"{settings.api_url}/connect/linkedin/callback",
        "scope": LI_SCOPES,
        "state": state,
    }
    return {"auth_url": f"{LI_AUTH_URL}?{urlencode(params)}"}


# ── OAuth callbacks ───────────────────────────────────────────────────────────

@router.get("/connect/youtube/callback")
def youtube_callback(code: str, state: str, db: Session = Depends(get_db)):
    try:
        user_id = verify_state(state)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or expired state")

    token_resp = httpx.post(YT_TOKEN_URL, data={
        "code": code,
        "client_id": settings.youtube_client_id,
        "client_secret": settings.youtube_client_secret,
        "redirect_uri": f"{settings.api_url}/connect/youtube/callback",
        "grant_type": "authorization_code",
    })
    token_resp.raise_for_status()
    tokens = token_resp.json()

    channel_resp = httpx.get(f"{YT_API}/channels", params={"part": "snippet", "mine": "true"},
                             headers={"Authorization": f"Bearer {tokens['access_token']}"})
    channel_resp.raise_for_status()
    items = channel_resp.json().get("items", [])
    if not items:
        raise HTTPException(status_code=502, detail="YouTube returned no channel for this token")
    channel = items[0]

    expires_at = datetime.now(tz=timezone.utc) + timedelta(seconds=tokens.get("expires_in", 3600))

    conn = db.query(PlatformConnection).filter_by(user_id=user_id, platform="youtube").first()
    if conn:
        conn.access_token = encrypt(tokens["access_token"])
        conn.refresh_token = encrypt(tokens["refresh_token"]) if tokens.get("refresh_token") else conn.refresh_token
        conn.token_expires_at = expires_at
        conn.platform_user_id = channel["id"]
        conn.platform_username = channel["snippet"]["title"]
        conn.status = "active"
    else:
        conn = PlatformConnection(
            user_id=user_id,
            platform="youtube",
            access_token=encrypt(tokens["access_token"]),
            refresh_token=encrypt(tokens["refresh_token"]) if tokens.get("refresh_token") else None,
            token_expires_at=expires_at,
            platform_user_id=channel["id"],
            platform_username=channel["snippet"]["title"],
        )
        db.add(conn)
    db.commit()

    return RedirectResponse(url=f"{settings.app_url}/connections?connected=youtube")


@router.get("/connect/instagram/callback")
def instagram_callback(code: str, state: str, db: Session = Depends(get_db)):
    try:
        user_id = verify_state(state)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or expired state")

    # Exchange code for short-lived token
    short_resp = httpx.post(IG_TOKEN_URL, data={
        "client_id": settings.instagram_client_id,
        "client_secret": settings.instagram_client_secret,
        "grant_type": "authorization_code",
        "redirect_uri": f"{settings.api_url}/connect/instagram/callback",
        "code": code,
    })
    short_resp.raise_for_status()
    short_data = short_resp.json()
    ig_user_id = str(short_data["user_id"])

    # Exchange for 60-day long-lived token
    long_resp = httpx.get(IG_EXCHANGE_URL, params={
        "grant_type": "ig_exchange_token",
        "client_secret": settings.instagram_client_secret,
        "access_token": short_data["access_token"],
    })
    long_resp.raise_for_status()
    long_data = long_resp.json()

    expires_at = datetime.now(tz=timezone.utc) + timedelta(seconds=long_data.get("expires_in", 5184000))

    # Get username
    user_resp = httpx.get(f"https://graph.instagram.com/{settings.instagram_api_version}/{ig_user_id}",
                          params={"fields": "username", "access_token": long_data["access_token"]})
    username = user_resp.json().get("username") if user_resp.is_success else None

    conn = db.query(PlatformConnection).filter_by(user_id=user_id, platform="instagram").first()
    if conn:
        conn.access_token = encrypt(long_data["access_token"])
        conn.token_expires_at = expires_at
        conn.platform_user_id = ig_user_id
        conn.platform_username = username
        conn.status = "active"
    else:
        conn = PlatformConnection(
            user_id=user_id,
            platform="instagram",
            access_token=encrypt(long_data["access_token"]),
            token_expires_at=expires_at,
            platform_user_id=ig_user_id,
            platform_username=username,
        )
        db.add(conn)
    db.commit()

    return RedirectResponse(url=f"{settings.app_url}/connections?connected=instagram")


@router.get("/connect/linkedin/callback")
def linkedin_callback(
    state: str,
    code: str | None = None,
    error: str | None = None,
    db: Session = Depends(get_db),
):
    try:
        user_id = verify_state(state)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid or expired state")

    # LinkedIn redirects back with ?error=user_cancelled_authorize when the member
    # declines; send them home without a scary 4xx.
    if error or not code:
        return RedirectResponse(url=f"{settings.app_url}/connections?error=linkedin_denied")

    token_resp = httpx.post(LI_TOKEN_URL, data={
        "grant_type": "authorization_code",
        "code": code,
        "client_id": settings.linkedin_client_id,
        "client_secret": settings.linkedin_client_secret,
        "redirect_uri": f"{settings.api_url}/connect/linkedin/callback",
    }, headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=15)
    if not token_resp.is_success:
        raise HTTPException(status_code=502, detail="LinkedIn token exchange failed")
    tokens = token_resp.json()

    # OpenID userinfo gives us the member URN id (`sub`) that ugcPosts needs as
    # the author, plus a display name.
    info_resp = httpx.get(
        LI_USERINFO_URL,
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
        timeout=15,
    )
    if not info_resp.is_success:
        raise HTTPException(status_code=502, detail="LinkedIn userinfo request failed")
    info = info_resp.json()
    member_id = info.get("sub")
    if not member_id:
        raise HTTPException(status_code=502, detail="LinkedIn returned no member id")
    display_name = info.get("name") or " ".join(
        x for x in (info.get("given_name"), info.get("family_name")) if x
    ) or None

    # Self-serve LinkedIn apps get a 60-day access token and no refresh token;
    # the publisher raises a non-retryable "reconnect" error once it expires.
    expires_at = datetime.now(tz=timezone.utc) + timedelta(seconds=tokens.get("expires_in", 60 * 60 * 24 * 60))

    conn = db.query(PlatformConnection).filter_by(user_id=user_id, platform="linkedin").first()
    if conn:
        # May be a token-less row created by manual/CSV import — upgrade it in place.
        conn.access_token = encrypt(tokens["access_token"])
        conn.refresh_token = encrypt(tokens["refresh_token"]) if tokens.get("refresh_token") else None
        conn.token_expires_at = expires_at
        conn.platform_user_id = member_id
        conn.platform_username = display_name
        conn.status = "active"
    else:
        conn = PlatformConnection(
            user_id=user_id,
            platform="linkedin",
            access_token=encrypt(tokens["access_token"]),
            refresh_token=encrypt(tokens["refresh_token"]) if tokens.get("refresh_token") else None,
            token_expires_at=expires_at,
            platform_user_id=member_id,
            platform_username=display_name,
        )
        db.add(conn)
    db.commit()

    return RedirectResponse(url=f"{settings.app_url}/connections?connected=linkedin")


# ── List + delete ─────────────────────────────────────────────────────────────

@router.get("/connections", response_model=list[ConnectionResponse])
def list_connections(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    from models.post import Post
    from sqlalchemy import func as sql_count_func
    connections = db.query(PlatformConnection).filter_by(user_id=current_user.id).all()
    counts = dict(
        db.query(Post.platform, sql_count_func.count(Post.id))
        .filter(Post.user_id == current_user.id)
        .group_by(Post.platform)
        .all()
    )
    return [
        ConnectionResponse(
            platform=conn.platform,
            status=conn.status,
            platform_username=conn.platform_username,
            last_synced_at=conn.last_synced_at,
            post_count=counts.get(conn.platform, 0),
            can_publish=bool(conn.access_token and conn.platform_user_id),
            token_expires_at=conn.token_expires_at,
        )
        for conn in connections
    ]


@router.delete("/connect/{platform}", status_code=204)
def disconnect(
    platform: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    conn = db.query(PlatformConnection).filter_by(user_id=current_user.id, platform=platform).first()
    if not conn:
        raise HTTPException(status_code=404, detail="Connection not found")
    from models.post import Post
    if platform == "linkedin":
        # LinkedIn history is user-entered (manual/CSV), not synced from the API,
        # so disconnecting only revokes publishing credentials and keeps posts.
        conn.access_token = None
        conn.refresh_token = None
        conn.token_expires_at = None
        conn.platform_user_id = None
        conn.platform_username = None
        conn.status = "active"
        db.commit()
        return
    # OAuth-synced platforms: drop the mirrored posts along with the connection.
    db.query(Post).filter_by(user_id=current_user.id, platform=platform).delete()
    db.delete(conn)
    db.commit()


# ── LinkedIn manual entry ─────────────────────────────────────────────────────

class LinkedInPostRequest(BaseModel):
    title: str | None = None
    content: str
    post_type: Literal["text", "image", "video", "article"]
    published_at: datetime


class PostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    platform: str
    title: str | None
    content: str | None
    post_type: str
    published_at: datetime


def _ensure_linkedin_connection(user_id: str, db: Session) -> None:
    """Create a linkedin platform_connections row if it doesn't exist."""
    exists = db.query(PlatformConnection).filter_by(user_id=user_id, platform="linkedin").first()
    if not exists:
        try:
            db.add(PlatformConnection(user_id=user_id, platform="linkedin"))
            db.commit()
        except IntegrityError:
            db.rollback()


@router.post("/connect/linkedin/posts", response_model=PostResponse, status_code=201)
def linkedin_manual_post(
    body: LinkedInPostRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    from models.post import Post
    _ensure_linkedin_connection(current_user.id, db)
    post = Post(
        user_id=current_user.id,
        platform="linkedin",
        platform_post_id=None,
        title=body.title,
        content=body.content,
        post_type=body.post_type,
        published_at=body.published_at,
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    return post


class ImportResponse(BaseModel):
    imported: int


@router.post("/connect/linkedin/import", response_model=ImportResponse)
async def linkedin_import(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
    file: UploadFile = File(...),
):
    from connectors.linkedin import parse_zip
    from models.post import Post
    zip_bytes = await file.read()
    if len(zip_bytes) > 50 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="File too large (max 50 MB)")
    try:
        normalized = parse_zip(zip_bytes)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))

    _ensure_linkedin_connection(current_user.id, db)
    imported = 0
    for np in normalized:
        # Deduplication: match on (user_id, published_at, content[:100])
        content_key = (np.content or "")[:100]
        existing = db.query(Post).filter(
            Post.user_id == current_user.id,
            Post.platform == "linkedin",
            Post.published_at == np.published_at,
            sql_func.substr(Post.content, 1, 100) == content_key if content_key else Post.content.is_(None),
        ).first()
        if existing:
            continue
        db.add(Post(
            user_id=current_user.id,
            platform="linkedin",
            platform_post_id=None,
            title=np.title,
            content=np.content,
            post_type=np.post_type,
            published_at=np.published_at,
            url=np.url,
        ))
        imported += 1
    db.commit()
    return {"imported": imported}
