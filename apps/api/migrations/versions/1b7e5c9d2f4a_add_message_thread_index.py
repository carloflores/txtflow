"""add message thread index

Revision ID: 1b7e5c9d2f4a
Revises: 9f2c7b1d4e6a
Create Date: 2026-12-14 05:15:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "1b7e5c9d2f4a"
down_revision: str | Sequence[str] | None = "9f2c7b1d4e6a"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_index(
        "ix_messages_thread",
        "messages",
        ["workspace_id", "phone_number", "occurred_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_messages_thread", table_name="messages")
