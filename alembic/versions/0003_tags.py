"""Sistema de etiquetas transversales normalizadas: tags y session_tags (HU-006).

Revision ID: 0003_tags
Revises: 0002_work_tracking_mode
Create Date: 2026-12-10
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0003_tags"
down_revision: str | Sequence[str] | None = "0002_work_tracking_mode"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "tags",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=60), nullable=False),
        sa.Column("slug", sa.String(length=60), nullable=False),
        sa.Column(
            "color",
            sa.String(length=7),
            server_default=sa.text("'#7aa2f7'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_tags_slug", "tags", ["slug"], unique=True)

    op.create_table(
        "session_tags",
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("tag_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["study_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["tag_id"], ["tags.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("session_id", "tag_id"),
    )
    op.create_index("ix_session_tags_tag_id", "session_tags", ["tag_id"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_session_tags_tag_id", table_name="session_tags")
    op.drop_table("session_tags")
    op.drop_index("ix_tags_slug", table_name="tags")
    op.drop_table("tags")
