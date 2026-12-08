from datetime import datetime, timedelta, timezone

from celery_app import celery_app
from database import SessionLocal
from models.scheduled_post import ScheduledPost, ScheduledPostStatus
from models.connection import PlatformConnection
from models.post import Post
from publishers.types import PublishError
from publishers.linkedin import LinkedInPublisher
from publishers.youtube import YouTubePublisher
from publishers.instagram import InstagramPublisher

MAX_ATTEMPTS = 3

# How long a claimed row may sit in `publishing` before we treat the worker that
# claimed it as dead. Comfortably longer than the publisher's own 30s timeout
# plus retries, so a slow-but-alive publish is never reclaimed underneath itself.
STALL_THRESHOLD = timedelta(minutes=15)


def _get_publisher(platform: str):
    if platform == "linkedin":
        return LinkedInPublisher()
    elif platform == "youtube":
        return YouTubePublisher()
    elif platform == "instagram":
        return InstagramPublisher()
    raise ValueError(f"No publisher for platform: {platform}")


def _run_publish(scheduled_post_id: str, db) -> None:
    sp = db.query(ScheduledPost).filter_by(id=scheduled_post_id).first()
    if not sp or sp.status not in (ScheduledPostStatus.scheduled, ScheduledPostStatus.publishing):
        return

    conn = db.query(PlatformConnection).filter_by(
        user_id=sp.user_id, platform=sp.platform, status="active"
    ).first()
    if not conn:
        sp.status = ScheduledPostStatus.failed
        sp.error_message = f"{sp.platform} account not connected"
        sp.publishing_started_at = None
        db.commit()
        return

    publisher = _get_publisher(sp.platform)

    # Committed before the outbound call so that if this process dies mid-request
    # the reaper can tell "never sent" from "outcome unknown".
    sp.publish_call_attempted_at = datetime.now(tz=timezone.utc)
    db.commit()

    try:
        platform_post_id = publisher.publish(sp, conn, db)
    except PublishError as e:
        sp.publish_attempts += 1
        sp.error_message = str(e)
        if not e.retryable or sp.publish_attempts >= MAX_ATTEMPTS:
            sp.status = ScheduledPostStatus.failed
        else:
            sp.status = ScheduledPostStatus.scheduled
        # The publisher raised, so the platform did not accept the post; the row
        # is safe to re-dispatch or to surface as failed.
        sp.publishing_started_at = None
        sp.publish_call_attempted_at = None
        db.commit()
        return
    except Exception as e:
        sp.publish_attempts += 1
        sp.error_message = f"Unexpected error: {str(e)[:200]}"
        if sp.publish_attempts >= MAX_ATTEMPTS:
            sp.status = ScheduledPostStatus.failed
        else:
            sp.status = ScheduledPostStatus.scheduled
        sp.publishing_started_at = None
        sp.publish_call_attempted_at = None
        db.commit()
        return

    sp.status = ScheduledPostStatus.published
    sp.platform_post_id = platform_post_id
    sp.error_message = None
    sp.publishing_started_at = None
    sp.publish_call_attempted_at = None
    db.commit()

    # Upsert Post record for analytics
    existing = db.query(Post).filter_by(
        user_id=sp.user_id, platform=sp.platform, platform_post_id=platform_post_id
    ).first()
    if not existing:
        db.add(Post(
            user_id=sp.user_id,
            platform=sp.platform,
            platform_post_id=platform_post_id,
            title=sp.title,
            content=sp.body,
            post_type=sp.post_type.value,
            published_at=datetime.now(tz=timezone.utc),
            url=None,
        ))
        db.commit()


@celery_app.task
def publish_scheduled_post_task(scheduled_post_id: str) -> None:
    db = SessionLocal()
    try:
        _run_publish(scheduled_post_id, db)
    finally:
        db.close()


@celery_app.task
def poll_and_dispatch_scheduled_posts() -> None:
    db = SessionLocal()
    try:
        now = datetime.now(tz=timezone.utc)
        due = db.query(ScheduledPost).filter(
            ScheduledPost.status == ScheduledPostStatus.scheduled,
            ScheduledPost.scheduled_for <= now,
        ).all()
        claimed_at = datetime.now(tz=timezone.utc)
        for sp in due:
            sp.status = ScheduledPostStatus.publishing
            sp.publishing_started_at = claimed_at
            sp.publish_call_attempted_at = None
        db.commit()
        for sp in due:
            publish_scheduled_post_task.delay(sp.id)
    finally:
        db.close()


@celery_app.task
def reap_stalled_publishes() -> None:
    """Recover rows stranded in `publishing` by a worker that died holding them.

    Without this a single crashed task — a deploy at the wrong moment, an OOM, a
    spot interruption — strands a scheduled post forever: the poller only picks
    up `scheduled` rows, so nothing ever looks at it again.

    Two cases, and the distinction matters because we cannot ask the platforms
    whether a post exists:

    * The outbound call was never made (`publish_call_attempted_at` is NULL).
      The platform never saw it, so the row goes back to `scheduled` and the
      poller retries it normally.
    * The call was in flight. The post may be live. Re-sending it would publish
      a duplicate to someone's real audience, which is worse than failing, so
      the row is marked failed with an explanation telling the user to check.
    """
    db = SessionLocal()
    try:
        cutoff = datetime.now(tz=timezone.utc) - STALL_THRESHOLD
        stalled = db.query(ScheduledPost).filter(
            ScheduledPost.status == ScheduledPostStatus.publishing,
            ScheduledPost.publishing_started_at.isnot(None),
            ScheduledPost.publishing_started_at < cutoff,
        ).all()

        for sp in stalled:
            if sp.publish_call_attempted_at is None:
                sp.status = ScheduledPostStatus.scheduled
                sp.publishing_started_at = None
            else:
                sp.status = ScheduledPostStatus.failed
                sp.error_message = (
                    f"Publishing was interrupted after the request was sent to "
                    f"{sp.platform}. The post may have gone out — check your "
                    f"{sp.platform} profile before scheduling it again."
                )
                sp.publishing_started_at = None
                sp.publish_call_attempted_at = None
        db.commit()
    finally:
        db.close()
