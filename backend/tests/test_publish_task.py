import os
os.environ["TESTING"] = "1"

import pytest
from unittest.mock import patch, MagicMock
from datetime import datetime, timezone, timedelta
from models import User, Tier
from models.scheduled_post import ScheduledPost, ScheduledPostStatus, PostType
from models.connection import PlatformConnection
from services.auth_service import hash_password
from services.crypto import encrypt


def _seed(db):
    user = User(email="pub@v.io", name="Pub", tier=Tier.premium,
                email_verified=True, password_hash=hash_password("pw"))
    db.add(user)
    db.commit()

    conn = PlatformConnection(
        user_id=user.id, platform="linkedin", status="active",
        access_token=encrypt("tok"), refresh_token=encrypt("ref"),
        platform_user_id="li-123",
    )
    db.add(conn)

    sp = ScheduledPost(
        user_id=user.id, platform="linkedin", post_type=PostType.text,
        body="Scheduled post", scheduled_for=datetime.now(tz=timezone.utc) - timedelta(minutes=1),
        status=ScheduledPostStatus.scheduled,
    )
    db.add(sp)
    db.commit()
    db.refresh(sp)
    return user, conn, sp


def test_publish_task_success(db):
    from tasks.publish import _run_publish

    user, conn, sp = _seed(db)

    with patch("tasks.publish.LinkedInPublisher") as MockPublisher:
        instance = MockPublisher.return_value
        instance.publish.return_value = "urn:li:share:123"
        _run_publish(sp.id, db)

    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.published
    assert sp.platform_post_id == "urn:li:share:123"
    assert sp.error_message is None

    from models.post import Post
    post = db.query(Post).filter_by(user_id=user.id, platform="linkedin").first()
    assert post is not None
    assert post.platform_post_id == "urn:li:share:123"


def test_publish_task_retryable_failure(db):
    from tasks.publish import _run_publish
    from publishers.types import PublishError

    user, conn, sp = _seed(db)

    with patch("tasks.publish.LinkedInPublisher") as MockPublisher:
        instance = MockPublisher.return_value
        instance.publish.side_effect = PublishError("server error", retryable=True)
        _run_publish(sp.id, db)

    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.scheduled
    assert sp.publish_attempts == 1
    assert "server error" in sp.error_message


def test_publish_task_non_retryable_failure(db):
    from tasks.publish import _run_publish
    from publishers.types import PublishError

    user, conn, sp = _seed(db)

    with patch("tasks.publish.LinkedInPublisher") as MockPublisher:
        instance = MockPublisher.return_value
        instance.publish.side_effect = PublishError("missing scope", retryable=False)
        _run_publish(sp.id, db)

    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.failed
    assert sp.publish_attempts == 1


def test_publish_task_fails_after_max_attempts(db):
    from tasks.publish import _run_publish
    from publishers.types import PublishError

    user, conn, sp = _seed(db)
    sp.publish_attempts = 2
    db.commit()

    with patch("tasks.publish.LinkedInPublisher") as MockPublisher:
        instance = MockPublisher.return_value
        instance.publish.side_effect = PublishError("rate limit", retryable=True)
        _run_publish(sp.id, db)

    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.failed
