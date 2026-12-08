from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from models import User, Tier


@dataclass
class NormalizedPost:
    platform_post_id: str | None
    title: str | None
    content: str | None
    post_type: str
    published_at: datetime
    url: str | None
    thumbnail_url: str | None
    view_count: int | None = None
    like_count: int | None = None
    comment_count: int | None = None


def get_fetch_params(user: User) -> tuple[int | None, datetime | None]:
    """Return (limit, after_date). free=10 posts no date filter; premium=no limit, last 6 months."""
    if user.tier == Tier.free:
        return 10, None
    after = datetime.now(tz=timezone.utc) - timedelta(days=180)
    return None, after


class TokenRevokedError(Exception):
    """Raised when a platform token is permanently revoked and cannot be refreshed."""
