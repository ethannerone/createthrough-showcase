from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from database import get_db
from models import User
from models.content_idea import ContentIdea, ContentIdeaTopic, IdeaStatus, TargetPlatform
from models.topic import Topic
from routers.users import get_current_user

router = APIRouter(prefix="/ideas", tags=["ideas"])


class IdeaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    body: str | None
    target_platform: str
    status: str
    scheduled_for: datetime | None
    linked_post_id: str | None
    topic_ids: list[str] = []
    created_at: datetime
    updated_at: datetime


class CreateIdeaRequest(BaseModel):
    title: str
    body: str | None = None
    target_platform: TargetPlatform = TargetPlatform.general
    status: IdeaStatus = IdeaStatus.idea
    scheduled_for: datetime | None = None
    topic_ids: list[str] = []


class PatchIdeaRequest(BaseModel):
    title: str | None = None
    body: str | None = None
    target_platform: TargetPlatform | None = None
    status: IdeaStatus | None = None
    scheduled_for: datetime | None = None
    linked_post_id: str | None = None
    topic_ids: list[str] | None = None


def _idea_to_response(idea: ContentIdea, db: Session) -> IdeaResponse:
    topic_ids = [row.topic_id for row in
                 db.query(ContentIdeaTopic).filter_by(content_idea_id=idea.id).all()]
    data = {c.key: getattr(idea, c.key) for c in idea.__table__.columns}
    data["topic_ids"] = topic_ids
    return IdeaResponse(**data)


@router.get("", response_model=list[IdeaResponse])
def list_ideas(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
    status: str | None = Query(None),
    platform: str | None = Query(None),
):
    q = db.query(ContentIdea).filter_by(user_id=current_user.id)
    if status:
        q = q.filter(ContentIdea.status == status)
    if platform:
        q = q.filter(ContentIdea.target_platform == platform)
    ideas = q.order_by(ContentIdea.created_at.desc()).all()
    return [_idea_to_response(idea, db) for idea in ideas]


@router.post("", response_model=IdeaResponse, status_code=201)
def create_idea(
    body: CreateIdeaRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    idea = ContentIdea(
        user_id=current_user.id,
        title=body.title,
        body=body.body,
        target_platform=body.target_platform,
        status=body.status,
        scheduled_for=body.scheduled_for,
    )
    db.add(idea)
    db.flush()
    for tid in body.topic_ids:
        db.add(ContentIdeaTopic(content_idea_id=idea.id, topic_id=tid))
    db.commit()
    db.refresh(idea)
    return _idea_to_response(idea, db)


@router.patch("/{idea_id}", response_model=IdeaResponse)
def patch_idea(
    idea_id: str,
    body: PatchIdeaRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    idea = db.query(ContentIdea).filter_by(id=idea_id, user_id=current_user.id).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    for field in ("title", "body", "target_platform", "status", "scheduled_for", "linked_post_id"):
        val = getattr(body, field)
        if val is not None:
            setattr(idea, field, val)
    if body.topic_ids is not None:
        db.query(ContentIdeaTopic).filter_by(content_idea_id=idea_id).delete()
        for tid in body.topic_ids:
            db.add(ContentIdeaTopic(content_idea_id=idea_id, topic_id=tid))
    db.commit()
    db.refresh(idea)
    return _idea_to_response(idea, db)


@router.delete("/{idea_id}", status_code=204)
def delete_idea(
    idea_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    idea = db.query(ContentIdea).filter_by(id=idea_id, user_id=current_user.id).first()
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    db.query(ContentIdeaTopic).filter_by(content_idea_id=idea_id).delete()
    db.delete(idea)
    db.commit()
