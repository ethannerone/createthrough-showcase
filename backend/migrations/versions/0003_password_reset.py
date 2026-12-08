"""password reset tokens

Adds users.reset_token (indexed, for lookup by token) and users.reset_sent_at
(for the 1-hour expiry check). Both nullable — existing rows have no pending
reset, which is the correct state.

Revision ID: 0003_password_reset
Revises: 0002_phase0_security
Create Date: 2026-09-16

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003_password_reset"
down_revision: Union[str, None] = "0002_phase0_security"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("reset_token", sa.String(), nullable=True))
    op.add_column("users", sa.Column("reset_sent_at", sa.DateTime(timezone=True), nullable=True))
    op.create_index("ix_users_reset_token", "users", ["reset_token"])


def downgrade() -> None:
    op.drop_index("ix_users_reset_token", table_name="users")
    op.drop_column("users", "reset_sent_at")
    op.drop_column("users", "reset_token")
