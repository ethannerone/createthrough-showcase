import uuid
import enum
from datetime import datetime
from sqlalchemy import String, DateTime, Enum as SAEnum, ForeignKey, Integer, Index, func
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class ScheduledPostStatus(str, enum.Enum):
    draft = "draft"
    scheduled = "scheduled"
    publishing = "publishing"
    published = "published"
    failed = "failed"


class PostType(str, enum.Enum):
    text = "text"
    article = "article"
    image = "image"
    video = "video"


class ScheduledPost(Base):
    __tablename__ = "scheduled_posts"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False, index=True)
    content_idea_id: Mapped[str | None] = mapped_column(
        String, ForeignKey("content_ideas.id", ondelete="SET NULL"), nullable=True
    )
    platform: Mapped[str] = mapped_column(String, nullable=False)
    post_type: Mapped[PostType] = mapped_column(SAEnum(PostType), nullable=False)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    body: Mapped[str] = mapped_column(String, nullable=False)
    media_url: Mapped[str | None] = mapped_column(String, nullable=True)
    scheduled_for: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[ScheduledPostStatus] = mapped_column(
        SAEnum(ScheduledPostStatus), nullable=False, default=ScheduledPostStatus.draft
    )
    platform_post_id: Mapped[str | None] = mapped_column(String, nullable=True)
    error_message: Mapped[str | None] = mapped_column(String, nullable=True)
    publish_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    # Set when the poller claims the row. A claim older than the stall threshold
    # means the worker died holding it.
    publishing_started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    # Set immediately before the outbound platform call. If this is set on a
    # stalled row, the post may already be live on the platform, so the row can
    # never be safely re-dispatched.
    publish_call_attempted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    __table_args__ = (
        Index("ix_scheduled_posts_user_status", "user_id", "status"),
        Index("ix_scheduled_posts_status_scheduled_for", "status", "scheduled_for"),
    )
