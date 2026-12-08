import uuid
import enum
from datetime import datetime
from sqlalchemy import String, DateTime, Enum as SAEnum, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class TargetPlatform(str, enum.Enum):
    linkedin = "linkedin"
    youtube = "youtube"
    instagram = "instagram"
    blog = "blog"
    general = "general"


class IdeaStatus(str, enum.Enum):
    idea = "idea"
    draft = "draft"
    scheduled = "scheduled"
    published = "published"


class ContentIdea(Base):
    __tablename__ = "content_ideas"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False, index=True)
    title: Mapped[str] = mapped_column(String, nullable=False)
    body: Mapped[str | None] = mapped_column(String, nullable=True)
    target_platform: Mapped[TargetPlatform] = mapped_column(SAEnum(TargetPlatform), nullable=False, default=TargetPlatform.general)
    status: Mapped[IdeaStatus] = mapped_column(SAEnum(IdeaStatus), nullable=False, default=IdeaStatus.idea)
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    linked_post_id: Mapped[str | None] = mapped_column(String, ForeignKey("posts.id", ondelete="SET NULL"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class ContentIdeaTopic(Base):
    __tablename__ = "content_idea_topics"

    content_idea_id: Mapped[str] = mapped_column(String, ForeignKey("content_ideas.id", ondelete="CASCADE"), primary_key=True)
    topic_id: Mapped[str] = mapped_column(String, ForeignKey("topics.id", ondelete="CASCADE"), primary_key=True)
