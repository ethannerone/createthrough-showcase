from datetime import datetime, timedelta, timezone
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import get_db
from models import User, Team, TeamMember, MemberStatus
from models.post import Post
from models.topic import Topic, PostTopic
from routers.users import get_current_user

router = APIRouter(prefix="/team", tags=["team"])


class MemberStats(BaseModel):
    user_id: str
    name: str
    streak_weeks: int
    posts_this_month: int
    last_post_date: str | None
    status: str
    topic_gaps: list[str]


class TeamAnalyticsResponse(BaseModel):
    team_id: str
    team_name: str
    active_this_month: int
    on_cadence: int
    gone_quiet: int
    total_posts_this_quarter: int
    members: list[MemberStats]


def _week_start(dt: datetime) -> datetime:
    d = dt.astimezone(timezone.utc)
    monday = d - timedelta(days=d.weekday())
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def _compute_streak(published_dates: list[datetime], now: datetime) -> int:
    if not published_dates:
        return 0
    weeks_with_posts = {_week_start(_ensure_utc(d)) for d in published_dates}
    streak = 0
    current = _week_start(now)
    while current in weeks_with_posts:
        streak += 1
        current -= timedelta(weeks=1)
    return streak


def _member_status(last_post: datetime | None, now: datetime) -> str:
    if last_post is None:
        return "gone_quiet"
    days = (now - _ensure_utc(last_post)).days
    if days <= 13:
        return "on_track"
    if days <= 20:
        return "nudge"
    return "gone_quiet"


def _topic_gaps(user_id: str, db: Session, now: datetime) -> list[str]:
    thirty_days_ago = now - timedelta(days=30)
    topics = db.query(Topic).filter_by(user_id=user_id).all()
    gaps = []
    for topic in topics:
        recent_post_count = (
            db.query(PostTopic)
            .join(Post, Post.id == PostTopic.post_id)
            .filter(
                PostTopic.topic_id == topic.id,
                Post.published_at >= thirty_days_ago,
            )
            .count()
        )
        if recent_post_count == 0:
            gaps.append(topic.name)
    return gaps


@router.get("/analytics", response_model=TeamAnalyticsResponse)
def team_analytics(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    team = db.query(Team).filter_by(owner_id=current_user.id).first()
    if not team:
        raise HTTPException(status_code=403, detail="Not a team owner")

    now = datetime.now(tz=timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    quarter_month = ((now.month - 1) // 3) * 3 + 1
    quarter_start = now.replace(month=quarter_month, day=1, hour=0, minute=0, second=0, microsecond=0)

    # Only active (consented) members are aggregated into team analytics.
    member_rows = db.query(TeamMember).filter_by(team_id=team.id, status=MemberStatus.active).all()
    member_ids = [m.user_id for m in member_rows]

    member_stats = []
    active_this_month = 0
    on_cadence = 0
    gone_quiet_count = 0
    total_posts_this_quarter = 0

    for uid in member_ids:
        user = db.query(User).filter_by(id=uid).first()
        if not user:
            continue
        posts = db.query(Post).filter_by(user_id=uid).all()
        published = [_ensure_utc(p.published_at) for p in posts]

        posts_this_month = sum(1 for d in published if d >= month_start)
        posts_this_quarter = sum(1 for d in published if d >= quarter_start)
        total_posts_this_quarter += posts_this_quarter

        last_post = max(published) if published else None
        streak = _compute_streak(published, now)
        status = _member_status(last_post, now)

        if posts_this_month > 0:
            active_this_month += 1
        if status == "on_track":
            on_cadence += 1
        if status == "gone_quiet":
            gone_quiet_count += 1

        gaps = _topic_gaps(uid, db, now)

        member_stats.append(MemberStats(
            user_id=uid,
            name=user.name,
            streak_weeks=streak,
            posts_this_month=posts_this_month,
            last_post_date=last_post.date().isoformat() if last_post else None,
            status=status,
            topic_gaps=gaps,
        ))

    member_stats.sort(key=lambda m: m.last_post_date or "")

    return TeamAnalyticsResponse(
        team_id=team.id,
        team_name=team.name,
        active_this_month=active_this_month,
        on_cadence=on_cadence,
        gone_quiet=gone_quiet_count,
        total_posts_this_quarter=total_posts_this_quarter,
        members=member_stats,
    )
