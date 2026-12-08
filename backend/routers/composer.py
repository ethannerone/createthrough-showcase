import os
from datetime import datetime, timezone
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from database import get_db
from models import User, Tier
from models.connection import PlatformConnection
from models.scheduled_post import ScheduledPost, ScheduledPostStatus, PostType
from routers.users import get_current_user

router = APIRouter(prefix="/composer", tags=["composer"])


class CreateScheduledPostRequest(BaseModel):
    platform: str
    post_type: PostType
    title: str | None = None
    body: str
    media_url: str | None = None
    scheduled_for: datetime
    content_idea_id: str | None = None


class PatchScheduledPostRequest(BaseModel):
    title: str | None = None
    body: str | None = None
    media_url: str | None = None
    scheduled_for: datetime | None = None


class ScheduledPostResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    platform: str
    post_type: PostType
    title: str | None
    body: str
    media_url: str | None
    scheduled_for: datetime
    status: ScheduledPostStatus
    platform_post_id: str | None
    error_message: str | None
    publish_attempts: int
    content_idea_id: str | None
    created_at: datetime
    updated_at: datetime


def _require_premium(user: User) -> None:
    if user.tier == Tier.free:
        raise HTTPException(status_code=403, detail="Post scheduling requires a Premium or Team plan.")


@router.post("/posts", response_model=ScheduledPostResponse, status_code=201)
def create_scheduled_post(
    body: CreateScheduledPostRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    _require_premium(current_user)
    conn = db.query(PlatformConnection).filter_by(
        user_id=current_user.id, platform=body.platform, status="active"
    ).first()
    if not conn:
        raise HTTPException(status_code=400, detail=f"Connect {body.platform} before scheduling a post.")
    if not conn.access_token or not conn.platform_user_id:
        # e.g. a LinkedIn row that only holds manually imported history.
        raise HTTPException(
            status_code=400,
            detail=f"Connect your {body.platform} account for publishing before scheduling a post.",
        )
    sp = ScheduledPost(
        user_id=current_user.id,
        platform=body.platform,
        post_type=body.post_type,
        title=body.title,
        body=body.body,
        media_url=body.media_url,
        scheduled_for=body.scheduled_for,
        status=ScheduledPostStatus.scheduled,
        content_idea_id=body.content_idea_id,
    )
    db.add(sp)
    db.commit()
    db.refresh(sp)
    return sp


@router.get("/posts", response_model=list[ScheduledPostResponse])
def list_scheduled_posts(
    current_user: Annotated[User, Depends(get_current_user)],
    status: str | None = None,
    limit: int = 20,
    offset: int = 0,
    db: Session = Depends(get_db),
):
    q = db.query(ScheduledPost).filter_by(user_id=current_user.id)
    if status:
        try:
            q = q.filter(ScheduledPost.status == ScheduledPostStatus(status))
        except ValueError:
            raise HTTPException(status_code=422, detail=f"Invalid status: {status}")
    return q.order_by(ScheduledPost.scheduled_for.desc()).offset(offset).limit(limit).all()


@router.patch("/posts/{post_id}", response_model=ScheduledPostResponse)
def patch_scheduled_post(
    post_id: str,
    body: PatchScheduledPostRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    sp = db.query(ScheduledPost).filter_by(id=post_id, user_id=current_user.id).first()
    if not sp:
        raise HTTPException(status_code=404, detail="Post not found")
    if sp.status not in (ScheduledPostStatus.draft, ScheduledPostStatus.scheduled):
        raise HTTPException(status_code=409, detail="Cannot edit a post that is already publishing, published, or failed.")
    if body.title is not None:
        sp.title = body.title
    if body.body is not None:
        sp.body = body.body
    if body.media_url is not None:
        sp.media_url = body.media_url
    if body.scheduled_for is not None:
        sp.scheduled_for = body.scheduled_for
    db.commit()
    db.refresh(sp)
    return sp


@router.delete("/posts/{post_id}", status_code=204)
def delete_scheduled_post(
    post_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    sp = db.query(ScheduledPost).filter_by(id=post_id, user_id=current_user.id).first()
    if not sp:
        raise HTTPException(status_code=404, detail="Post not found")
    if sp.status not in (ScheduledPostStatus.draft, ScheduledPostStatus.scheduled, ScheduledPostStatus.failed):
        raise HTTPException(status_code=409, detail="Cannot delete a post that is currently publishing or published.")
    db.delete(sp)
    db.commit()


@router.post("/posts/{post_id}/publish-now", response_model=ScheduledPostResponse)
def publish_now(
    post_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    _require_premium(current_user)
    sp = db.query(ScheduledPost).filter_by(id=post_id, user_id=current_user.id).first()
    if not sp:
        raise HTTPException(status_code=404, detail="Post not found")
    if sp.status in (ScheduledPostStatus.published, ScheduledPostStatus.publishing):
        raise HTTPException(status_code=409, detail="Post is already published or currently publishing.")

    sp.scheduled_for = datetime.now(tz=timezone.utc)
    sp.status = ScheduledPostStatus.scheduled
    db.commit()

    if not os.getenv("TESTING"):
        from tasks.publish import publish_scheduled_post_task
        publish_scheduled_post_task.delay(sp.id)

    db.refresh(sp)
    return sp
