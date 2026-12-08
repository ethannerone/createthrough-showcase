from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import User
from models.content_idea import ContentIdea, ContentIdeaTopic
from models.post import Post
from models.topic import Topic, PostTopic
from routers.users import get_current_user

router = APIRouter(prefix="/analytics", tags=["analytics"])


def _ensure_utc(dt: datetime) -> datetime:
    """Normalize naive datetimes (treated as UTC by SQLite) to UTC-aware."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _week_start(dt: datetime) -> datetime:
    d = _ensure_utc(dt)
    monday = d - timedelta(days=d.weekday())
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def _compute_streak(published_dates: list[datetime], now: datetime) -> int:
    if not published_dates:
        return 0
    weeks_with_posts = {_week_start(d) for d in published_dates}
    streak = 0
    current = _week_start(now)
    while current in weeks_with_posts:
        streak += 1
        current -= timedelta(weeks=1)
    return streak


class AnalyticsOverview(BaseModel):
    streak_weeks: int
    posts_this_week: int
    posts_this_month: int
    posts_this_quarter: int
    cadence_goal_per_week: int
    on_track: bool
    days_since_last_post: int | None
    total_views: int
    total_likes: int
    total_comments: int


class TopicAnalytics(BaseModel):
    topic_id: str
    name: str
    color: str | None
    post_count: int
    idea_count: int


@router.get("/overview", response_model=AnalyticsOverview)
def analytics_overview(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    now = datetime.now(tz=timezone.utc)
    week_start = _week_start(now)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    quarter_month = ((now.month - 1) // 3) * 3 + 1
    quarter_start = now.replace(month=quarter_month, day=1, hour=0, minute=0, second=0, microsecond=0)

    posts = db.query(Post).filter_by(user_id=current_user.id).all()

    published_dates = [_ensure_utc(p.published_at) for p in posts]
    streak = _compute_streak(published_dates, now)

    posts_this_week = sum(1 for d in published_dates if d >= week_start)
    posts_this_month = sum(1 for d in published_dates if d >= month_start)
    posts_this_quarter = sum(1 for d in published_dates if d >= quarter_start)

    days_since = None
    if published_dates:
        latest = max(published_dates)
        days_since = (now - latest).days

    total_views = sum(p.view_count or 0 for p in posts)
    total_likes = sum(p.like_count or 0 for p in posts)
    total_comments = sum(p.comment_count or 0 for p in posts)

    on_track = posts_this_week >= current_user.cadence_goal_per_week

    return AnalyticsOverview(
        streak_weeks=streak,
        posts_this_week=posts_this_week,
        posts_this_month=posts_this_month,
        posts_this_quarter=posts_this_quarter,
        cadence_goal_per_week=current_user.cadence_goal_per_week,
        on_track=on_track,
        days_since_last_post=days_since,
        total_views=total_views,
        total_likes=total_likes,
        total_comments=total_comments,
    )


@router.get("/topics", response_model=list[TopicAnalytics])
def analytics_topics(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    topics = db.query(Topic).filter_by(user_id=current_user.id).all()
    result = []
    for topic in topics:
        post_count = db.query(PostTopic).filter_by(topic_id=topic.id).count()
        idea_count = (
            db.query(ContentIdeaTopic)
            .filter_by(topic_id=topic.id)
            .join(ContentIdea, ContentIdea.id == ContentIdeaTopic.content_idea_id)
            .filter(ContentIdea.user_id == current_user.id)
            .count()
        )
        result.append(TopicAnalytics(
            topic_id=topic.id,
            name=topic.name,
            color=topic.color,
            post_count=post_count,
            idea_count=idea_count,
        ))
    return result
