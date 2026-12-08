import os
os.environ["TESTING"] = "1"

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pytest

from models.connection import PlatformConnection
from models.scheduled_post import PostType, ScheduledPost, ScheduledPostStatus
from tasks.publish import (
    STALL_THRESHOLD,
    _run_publish,
    poll_and_dispatch_scheduled_posts,
    reap_stalled_publishes,
)


class _NoCloseSession:
    """The tasks own their session and close it in a finally block. Closing the
    test session would detach every instance and break the assertions, so hand
    the task a proxy whose close() is a no-op."""

    def __init__(self, session):
        self._session = session

    def __getattr__(self, name):
        return getattr(self._session, name)

    def close(self):
        pass


def _scheduled_post(db, user_id, **overrides):
    defaults = dict(
        user_id=user_id,
        platform="linkedin",
        post_type=PostType.text,
        body="hello",
        scheduled_for=datetime.now(tz=timezone.utc) - timedelta(minutes=1),
        status=ScheduledPostStatus.scheduled,
    )
    defaults.update(overrides)
    sp = ScheduledPost(**defaults)
    db.add(sp)
    db.commit()
    db.refresh(sp)
    return sp


def _stalled(db, user_id, call_attempted: bool):
    started = datetime.now(tz=timezone.utc) - STALL_THRESHOLD - timedelta(minutes=1)
    return _scheduled_post(
        db, user_id,
        status=ScheduledPostStatus.publishing,
        publishing_started_at=started,
        publish_call_attempted_at=started if call_attempted else None,
    )


def test_poller_stamps_the_claim(db, free_user):
    sp = _scheduled_post(db, free_user.id)
    with patch("tasks.publish.SessionLocal", return_value=_NoCloseSession(db)), \
         patch("tasks.publish.publish_scheduled_post_task") as task:
        task.delay = MagicMock()
        poll_and_dispatch_scheduled_posts()
    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.publishing
    assert sp.publishing_started_at is not None
    assert sp.publish_call_attempted_at is None


def test_reaper_requeues_when_platform_was_never_called(db, free_user):
    """Worker died before the outbound request: the platform never saw it, so
    the row is safe to publish normally."""
    sp = _stalled(db, free_user.id, call_attempted=False)
    with patch("tasks.publish.SessionLocal", return_value=_NoCloseSession(db)):
        reap_stalled_publishes()
    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.scheduled
    assert sp.publishing_started_at is None


def test_reaper_fails_closed_when_the_outcome_is_unknown(db, free_user):
    """Worker died with a request in flight: the post may be live, so it must
    never be auto-retried — that would duplicate it on a real audience."""
    sp = _stalled(db, free_user.id, call_attempted=True)
    with patch("tasks.publish.SessionLocal", return_value=_NoCloseSession(db)):
        reap_stalled_publishes()
    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.failed
    assert "may have gone out" in sp.error_message
    assert "linkedin" in sp.error_message


def test_reaper_leaves_fresh_claims_alone(db, free_user):
    """A publish that is merely slow must not be reclaimed underneath itself."""
    sp = _scheduled_post(
        db, free_user.id,
        status=ScheduledPostStatus.publishing,
        publishing_started_at=datetime.now(tz=timezone.utc) - timedelta(minutes=1),
    )
    with patch("tasks.publish.SessionLocal", return_value=_NoCloseSession(db)):
        reap_stalled_publishes()
    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.publishing


def test_reaper_ignores_other_statuses(db, free_user):
    old = datetime.now(tz=timezone.utc) - STALL_THRESHOLD - timedelta(hours=2)
    published = _scheduled_post(db, free_user.id, status=ScheduledPostStatus.published,
                                publishing_started_at=old)
    draft = _scheduled_post(db, free_user.id, status=ScheduledPostStatus.draft)
    with patch("tasks.publish.SessionLocal", return_value=_NoCloseSession(db)):
        reap_stalled_publishes()
    db.refresh(published); db.refresh(draft)
    assert published.status == ScheduledPostStatus.published
    assert draft.status == ScheduledPostStatus.draft


def test_publish_marks_the_call_before_sending(db, free_user):
    """The marker must be committed before the request leaves, or a crash mid-call
    is indistinguishable from a crash before it."""
    sp = _scheduled_post(db, free_user.id, status=ScheduledPostStatus.publishing)
    db.add(PlatformConnection(user_id=free_user.id, platform="linkedin",
                              access_token="enc", platform_user_id="m1", status="active"))
    db.commit()

    seen = {}

    class RecordingPublisher:
        def publish(self, post, connection, session=None):
            # _run_publish commits the marker before calling us, so by the time
            # the publisher runs it is durable rather than pending.
            seen["attempted_at"] = post.publish_call_attempted_at
            return "urn:li:share:1"

    with patch("tasks.publish._get_publisher", return_value=RecordingPublisher()):
        _run_publish(sp.id, db)

    assert seen["attempted_at"] is not None
    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.published
    # Markers are cleared once the row reaches a resting state.
    assert sp.publishing_started_at is None
    assert sp.publish_call_attempted_at is None


def test_failed_publish_clears_markers_so_it_is_not_reaped_twice(db, free_user):
    from publishers.types import PublishError
    sp = _scheduled_post(db, free_user.id, status=ScheduledPostStatus.publishing)
    db.add(PlatformConnection(user_id=free_user.id, platform="linkedin",
                              access_token="enc", platform_user_id="m1", status="active"))
    db.commit()

    class FailingPublisher:
        def publish(self, post, connection, session=None):
            raise PublishError("nope", retryable=False)

    with patch("tasks.publish._get_publisher", return_value=FailingPublisher()):
        _run_publish(sp.id, db)

    db.refresh(sp)
    assert sp.status == ScheduledPostStatus.failed
    assert sp.publishing_started_at is None
    assert sp.publish_call_attempted_at is None
