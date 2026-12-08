"""reclaim scheduled posts stranded in the publishing state

The poller flips a due post to 'publishing' before handing it to a worker, and
nothing reclaimed the row if that worker then died. Two timestamps make the row
recoverable, and distinguish the two cases that matter:

- publishing_started_at      — when the poller claimed it; identifies a stall.
- publish_call_attempted_at  — set immediately before the outbound platform
                               call. If it is set on a stalled row, the post may
                               already be live, so the row must not be retried
                               automatically.

Revision ID: 0004_publish_reclaim
Revises: 0003_password_reset
Create Date: 2026-09-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_publish_reclaim"
down_revision: Union[str, None] = "0003_password_reset"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "scheduled_posts",
        sa.Column("publishing_started_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "scheduled_posts",
        sa.Column("publish_call_attempted_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("scheduled_posts", "publish_call_attempted_at")
    op.drop_column("scheduled_posts", "publishing_started_at")
