from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from database import get_db
from models import User
from models.post import Post
from models.topic import PostTopic
from routers.users import get_current_user

router = APIRouter(prefix="/posts", tags=["posts"])


class PostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    platform: str
    platform_post_id: str | None
    title: str | None
    content: str | None
    post_type: str
    published_at: datetime
    url: str | None
    thumbnail_url: str | None
    view_count: int | None
    like_count: int | None
    comment_count: int | None


class PostsPage(BaseModel):
    posts: list[PostResponse]
    total: int
    page: int
    pages: int


@router.get("", response_model=PostsPage)
def list_posts(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
    platform: str | None = Query(None),
    topic_id: str | None = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
):
    q = db.query(Post).filter(Post.user_id == current_user.id)
    if platform:
        q = q.filter(Post.platform == platform)
    if topic_id:
        q = q.join(PostTopic, PostTopic.post_id == Post.id).filter(PostTopic.topic_id == topic_id)
    total = q.count()
    posts = q.order_by(Post.published_at.desc()).offset((page - 1) * limit).limit(limit).all()
    return PostsPage(
        posts=posts,
        total=total,
        page=page,
        pages=max(1, -(-total // limit)),
    )
