import uuid
from datetime import datetime
from sqlalchemy import String, DateTime, func, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from database import Base


class PlatformConnection(Base):
    __tablename__ = "platform_connections"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id: Mapped[str] = mapped_column(String, ForeignKey("users.id"), nullable=False, index=True)
    platform: Mapped[str] = mapped_column(String, nullable=False)        # youtube | instagram | linkedin
    status: Mapped[str] = mapped_column(String, nullable=False, default="active")  # active | error
    access_token: Mapped[str | None] = mapped_column(String, nullable=True)   # Fernet-encrypted
    refresh_token: Mapped[str | None] = mapped_column(String, nullable=True)  # Fernet-encrypted
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    platform_user_id: Mapped[str | None] = mapped_column(String, nullable=True)
    platform_username: Mapped[str | None] = mapped_column(String, nullable=True)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        UniqueConstraint("user_id", "platform", name="uq_user_platform"),
    )
