"""add plugins

Revision ID: 9f2c7b1d4e6a
Revises: ab210755b63c
Create Date: 2026-12-14 10:00:00.000000
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "9f2c7b1d4e6a"
down_revision: str | Sequence[str] | None = "ab210755b63c"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "plugins",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(length=48), nullable=False),
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("version", sa.String(length=32), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("author", sa.String(length=80), nullable=False),
        sa.Column("icon", sa.String(length=32), nullable=False),
        sa.Column("manifest", sa.JSON(), nullable=False),
        sa.Column("source", sa.String(length=16), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.Column("installed_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["installed_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_plugins_installed_by_id"), "plugins", ["installed_by_id"], unique=False
    )
    op.create_index(op.f("ix_plugins_slug"), "plugins", ["slug"], unique=True)

    op.create_table(
        "plugin_files",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("plugin_id", sa.Uuid(), nullable=False),
        sa.Column("path", sa.String(length=200), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("content_type", sa.String(length=100), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["plugin_id"], ["plugins.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("plugin_id", "path", name="uq_plugin_file_path"),
    )
    op.create_index(op.f("ix_plugin_files_plugin_id"), "plugin_files", ["plugin_id"], unique=False)

    op.create_table(
        "plugin_records",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("workspace_id", sa.Uuid(), nullable=False),
        sa.Column("plugin_id", sa.Uuid(), nullable=False),
        sa.Column("collection", sa.String(length=48), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.Column("search_text", sa.Text(), nullable=False),
        sa.Column("created_by_id", sa.Uuid(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["created_by_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["plugin_id"], ["plugins.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["workspace_id"], ["workspaces.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_plugin_records_plugin_id"), "plugin_records", ["plugin_id"], unique=False
    )
    op.create_index(
        op.f("ix_plugin_records_workspace_id"), "plugin_records", ["workspace_id"], unique=False
    )
    op.create_index(
        "ix_plugin_records_scope",
        "plugin_records",
        ["workspace_id", "plugin_id", "collection"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_plugin_records_scope", table_name="plugin_records")
    op.drop_index(op.f("ix_plugin_records_workspace_id"), table_name="plugin_records")
    op.drop_index(op.f("ix_plugin_records_plugin_id"), table_name="plugin_records")
    op.drop_table("plugin_records")
    op.drop_index(op.f("ix_plugin_files_plugin_id"), table_name="plugin_files")
    op.drop_table("plugin_files")
    op.drop_index(op.f("ix_plugins_slug"), table_name="plugins")
    op.drop_index(op.f("ix_plugins_installed_by_id"), table_name="plugins")
    op.drop_table("plugins")
