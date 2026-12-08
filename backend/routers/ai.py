import json
from datetime import datetime, timezone
from typing import Annotated

import anthropic
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from config import settings
from database import get_db
from models import User
from models.ai_suggestion import AISuggestion
from models.post import Post
from models.topic import Topic, PostTopic
from routers.users import get_current_user
from services.ratelimit import rate_limit, enforce_daily_quota

router = APIRouter(prefix="/ai", tags=["ai"])

REDIS_KEY_PREFIX = "ai:suggestions:"
REDIS_TTL = 60 * 60 * 24  # 24 hours
# Hard ceiling on cost-bearing AI regenerations per user per day.
DAILY_REFRESH_LIMIT = 10


def get_redis():
    import redis as redis_lib
    try:
        client = redis_lib.from_url(settings.redis_url, decode_responses=True, socket_connect_timeout=1)
        client.ping()
        return client
    except Exception:
        return None


class SuggestionItem(BaseModel):
    title: str
    rationale: str
    suggested_platform: str
    suggested_topic: str


def _generate_suggestions(user: User, db: Session) -> list[dict]:
    posts = (
        db.query(Post)
        .filter_by(user_id=user.id)
        .order_by(Post.published_at.desc())
        .limit(20)
        .all()
    )
    topics = db.query(Topic).filter_by(user_id=user.id).all()

    post_lines = []
    for p in posts:
        topic_names = [
            t.name for t in db.query(Topic)
            .join(PostTopic, PostTopic.topic_id == Topic.id)
            .filter(PostTopic.post_id == p.id)
            .all()
        ]
        snippet = (p.title or p.content or "")[:120]
        post_lines.append(f"- [{p.platform}] {snippet} (topics: {', '.join(topic_names) or 'none'})")

    topic_names_list = [t.name for t in topics]
    topic_dist_lines = []
    for t in topics:
        from models.topic import PostTopic as PT
        count = db.query(PT).filter_by(topic_id=t.id).count()
        topic_dist_lines.append(f"- {t.name}: {count} posts")

    user_prompt = f"""Here are my recent posts:
{chr(10).join(post_lines) if post_lines else "(no posts yet)"}

My content topics: {', '.join(topic_names_list) if topic_names_list else "(none defined)"}

Topic distribution:
{chr(10).join(topic_dist_lines) if topic_dist_lines else "(no topics)"}

Suggest 5 new content ideas that:
- Fill gaps in my topic coverage
- Match platforms I'm already active on
- Are specific and actionable (not generic)

Return JSON: [{{"title": "...", "rationale": "...", "suggested_platform": "...", "suggested_topic": "..."}}]"""

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    message = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system="You are a content strategist helping a creator grow their personal brand.",
        messages=[{"role": "user", "content": user_prompt}],
    )
    raw = message.content[0].text
    return json.loads(raw)


@router.get("/suggestions", response_model=list[SuggestionItem])
def get_suggestions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    redis = get_redis()
    cache_key = f"{REDIS_KEY_PREFIX}{current_user.id}"

    if redis:
        cached = redis.get(cache_key)
        if cached:
            return json.loads(cached)

    row = db.query(AISuggestion).filter_by(user_id=current_user.id).first()
    if row:
        if redis:
            redis.setex(cache_key, REDIS_TTL, json.dumps(row.suggestions))
        return row.suggestions

    try:
        suggestions = _generate_suggestions(current_user, db)
    except Exception:
        raise HTTPException(status_code=502, detail="AI suggestions temporarily unavailable")

    post_count = db.query(Post).filter_by(user_id=current_user.id).count()
    db.add(AISuggestion(
        user_id=current_user.id,
        suggestions=suggestions,
        generated_at=datetime.now(tz=timezone.utc),
        post_count_at_generation=post_count,
    ))
    db.commit()
    if redis:
        redis.setex(cache_key, REDIS_TTL, json.dumps(suggestions))
    return suggestions


@router.post(
    "/suggestions/refresh",
    response_model=list[SuggestionItem],
    dependencies=[Depends(rate_limit(5, 60, "ai-refresh-ip"))],
)
def refresh_suggestions(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    # Per-user daily ceiling so a single account cannot run up unbounded Anthropic spend.
    enforce_daily_quota(current_user.id, DAILY_REFRESH_LIMIT, "ai-refresh-daily")

    redis = get_redis()
    cache_key = f"{REDIS_KEY_PREFIX}{current_user.id}"
    if redis:
        redis.delete(cache_key)

    db.query(AISuggestion).filter_by(user_id=current_user.id).delete()
    db.commit()

    try:
        suggestions = _generate_suggestions(current_user, db)
    except Exception:
        raise HTTPException(status_code=502, detail="AI suggestions temporarily unavailable")

    post_count = db.query(Post).filter_by(user_id=current_user.id).count()
    db.add(AISuggestion(
        user_id=current_user.id,
        suggestions=suggestions,
        generated_at=datetime.now(tz=timezone.utc),
        post_count_at_generation=post_count,
    ))
    db.commit()
    if redis:
        redis.setex(cache_key, REDIS_TTL, json.dumps(suggestions))
    return suggestions
