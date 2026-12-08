"""phase 0 security: verification_sent_at, team_members.status, processed_webhook_events

Incremental delta on top of the baseline. Adds:
- users.verification_sent_at        (email-verification token expiry — H1/M6)
- team_members.status               (invite-consent flow — H6)
- processed_webhook_events table    (Stripe webhook idempotency — H5)

Existing rows: team_members.status defaults to 'active' so members that predate the
invite flow remain active; verification_sent_at is left NULL (treated as non-expiring
until a new token is issued).

Revision ID: 0002_phase0_security
Revises: 0001_initial
Create Date: 2026-06-10

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0002_phase0_security"
down_revision: Union[str, None] = "0001_initial"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "users",
        sa.Column("verification_sent_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "team_members",
        sa.Column("status", sa.String(length=16), nullable=False, server_default="active"),
    )
    op.create_table(
        "processed_webhook_events",
        sa.Column("event_id", sa.String(), nullable=False),
        sa.Column("event_type", sa.String(), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=True),
        sa.PrimaryKeyConstraint("event_id"),
    )


def downgrade() -> None:
    op.drop_table("processed_webhook_events")
    op.drop_column("team_members", "status")
    op.drop_column("users", "verification_sent_at")
