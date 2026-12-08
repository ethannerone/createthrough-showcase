import os
os.environ["TESTING"] = "1"

import pytest
from datetime import datetime, timezone, timedelta
from models.scheduled_post import ScheduledPost, ScheduledPostStatus, PostType
from models import User, Tier
from services.auth_service import hash_password


def test_scheduled_post_create(db):
    user = User(email="c@v.io", name="C", tier=Tier.premium,
                email_verified=True, password_hash=hash_password("pw"))
    db.add(user)
    db.commit()

    sp = ScheduledPost(
        user_id=user.id,
        platform="linkedin",
        post_type=PostType.text,
        body="Hello world",
        scheduled_for=datetime.now(tz=timezone.utc) + timedelta(hours=1),
        status=ScheduledPostStatus.scheduled,
    )
    db.add(sp)
    db.commit()
    db.refresh(sp)

    assert sp.id is not None
    assert sp.status == ScheduledPostStatus.scheduled
    assert sp.publish_attempts == 0
    assert sp.platform_post_id is None


def test_scheduled_post_optional_fields(db):
    user = User(email="d@v.io", name="D", tier=Tier.premium,
                email_verified=True, password_hash=hash_password("pw"))
    db.add(user)
    db.commit()

    sp = ScheduledPost(
        user_id=user.id,
        platform="instagram",
        post_type=PostType.image,
        body="Caption here",
        media_url="https://example.com/img.jpg",
        scheduled_for=datetime.now(tz=timezone.utc),
        status=ScheduledPostStatus.draft,
    )
    db.add(sp)
    db.commit()
    db.refresh(sp)

    assert sp.media_url == "https://example.com/img.jpg"
    assert sp.title is None
    assert sp.error_message is None
