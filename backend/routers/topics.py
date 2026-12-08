from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session

from database import get_db
from models import User
from models.topic import Topic, PostTopic
from models.content_idea import ContentIdeaTopic
from routers.users import get_current_user

router = APIRouter(prefix="/topics", tags=["topics"])


class TopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    color: str | None


class CreateTopicRequest(BaseModel):
    name: str
    color: str | None = None


class PatchTopicRequest(BaseModel):
    name: str | None = None
    color: str | None = None


@router.get("", response_model=list[TopicResponse])
def list_topics(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    return db.query(Topic).filter_by(user_id=current_user.id).all()


@router.post("", response_model=TopicResponse, status_code=201)
def create_topic(
    body: CreateTopicRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    topic = Topic(user_id=current_user.id, name=body.name, color=body.color)
    db.add(topic)
    db.commit()
    db.refresh(topic)
    return topic


@router.patch("/{topic_id}", response_model=TopicResponse)
def patch_topic(
    topic_id: str,
    body: PatchTopicRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    topic = db.query(Topic).filter_by(id=topic_id, user_id=current_user.id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    if body.name is not None:
        topic.name = body.name
    if body.color is not None:
        topic.color = body.color
    db.commit()
    db.refresh(topic)
    return topic


@router.delete("/{topic_id}", status_code=204)
def delete_topic(
    topic_id: str,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Session = Depends(get_db),
):
    topic = db.query(Topic).filter_by(id=topic_id, user_id=current_user.id).first()
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
    db.query(PostTopic).filter_by(topic_id=topic_id).delete()
    db.query(ContentIdeaTopic).filter_by(topic_id=topic_id).delete()
    db.delete(topic)
    db.commit()
