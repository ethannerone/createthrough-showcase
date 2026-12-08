from typing import Protocol
from sqlalchemy.orm import Session
from models.scheduled_post import ScheduledPost
from models.connection import PlatformConnection


class PublishError(Exception):
    def __init__(self, message: str, retryable: bool = True):
        super().__init__(message)
        self.retryable = retryable


class Publisher(Protocol):
    def publish(self, post: ScheduledPost, connection: PlatformConnection, db: Session | None = None) -> str:
        """Publish the post. Returns platform_post_id. Raises PublishError on failure."""
        ...
