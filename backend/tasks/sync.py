from datetime import datetime, timezone
from sqlalchemy.orm import Session

from celery_app import celery_app
from connectors.types import TokenRevokedError
from database import SessionLocal
from models import User
from models.connection import PlatformConnection
from models.post import Post


def send_platform_reconnect_email(email: str, name: str, platform: str) -> None:
    """Stub: replace with proper reconnect email template."""
    try:
        from services.email_service import send_payment_warning_email as _fallback
        _fallback(email, name)
    except Exception:
        pass


def get_connector(platform: str):
    if platform == "youtube":
        import connectors.youtube as c
    elif platform == "instagram":
        import connectors.instagram as c
    else:
        raise ValueError(f"No connector for platform: {platform}")
    return c


def _sync_platform(user_id: str, platform: str, db: Session) -> None:
    conn = db.query(PlatformConnection).filter_by(user_id=user_id, platform=platform, status="active").first()
    if not conn:
        return

    connector = get_connector(platform)
    try:
        conn = connector.refresh_token_if_needed(conn, db)
        posts = connector.fetch_posts(conn, db)
    except Exception as e:
        if isinstance(e, TokenRevokedError):
            conn.status = "error"
            db.commit()
            try:
                user = db.query(User).filter_by(id=user_id).first()
                if user:
                    send_platform_reconnect_email(user.email, user.name, platform)
            except Exception:
                pass
        else:
            raise
        return

    for np in posts:
        if np.platform_post_id is None:
            continue
        existing = db.query(Post).filter_by(
            user_id=user_id,
            platform=platform,
            platform_post_id=np.platform_post_id,
        ).first()
        if existing:
            existing.view_count = np.view_count
            existing.like_count = np.like_count
            existing.comment_count = np.comment_count
        else:
            db.add(Post(
                user_id=user_id,
                platform=platform,
                platform_post_id=np.platform_post_id,
                title=np.title,
                content=np.content,
                post_type=np.post_type,
                published_at=np.published_at,
                url=np.url,
                thumbnail_url=np.thumbnail_url,
                view_count=np.view_count,
                like_count=np.like_count,
                comment_count=np.comment_count,
            ))

    conn.last_synced_at = datetime.now(tz=timezone.utc)
    db.commit()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=300)
def sync_platform_task(self, user_id: str, platform: str) -> None:
    db = SessionLocal()
    try:
        _sync_platform(user_id, platform, db)
    except Exception as exc:
        raise self.retry(exc=exc)
    finally:
        db.close()


@celery_app.task
def sync_all_users_task() -> None:
    db = SessionLocal()
    try:
        connections = db.query(PlatformConnection).filter(
            PlatformConnection.status == "active",
            PlatformConnection.platform != "linkedin",
        ).all()
        for conn in connections:
            sync_platform_task.delay(conn.user_id, conn.platform)
    finally:
        db.close()
