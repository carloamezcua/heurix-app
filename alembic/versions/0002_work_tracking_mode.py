"""Modo Trabajo por espacio/proyecto: tracking_mode, work_block_type y post_energy_level (HU-005).

Revision ID: 0002_work_tracking_mode
Revises: 0001_initial_schema
Create Date: 2026-12-10
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0002_work_tracking_mode"
down_revision: str | Sequence[str] | None = "0001_initial_schema"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "subjects",
        sa.Column(
            "tracking_mode",
            sa.String(length=20),
            server_default=sa.text("'study'"),
            nullable=False,
        ),
    )
    op.create_check_constraint(
        "ck_subjects_tracking_mode",
        "subjects",
        "tracking_mode IN ('study', 'work')",
    )

    op.add_column(
        "study_sessions",
        sa.Column("post_energy_level", sa.Integer(), nullable=True),
    )
    op.add_column(
        "study_sessions",
        sa.Column("work_block_type", sa.String(length=20), nullable=True),
    )
    op.alter_column(
        "study_sessions",
        "medium",
        existing_type=sa.String(length=30),
        nullable=True,
    )
    op.create_check_constraint(
        "ck_sessions_post_energy_range",
        "study_sessions",
        "post_energy_level IS NULL OR (post_energy_level >= 1 AND post_energy_level <= 5)",
    )
    op.create_check_constraint(
        "ck_sessions_work_block_type",
        "study_sessions",
        "work_block_type IS NULL OR work_block_type IN ('profundo', 'fragmentado', 'superficial')",
    )


def downgrade() -> None:
    op.drop_constraint("ck_sessions_work_block_type", "study_sessions", type_="check")
    op.drop_constraint("ck_sessions_post_energy_range", "study_sessions", type_="check")
    op.execute("UPDATE study_sessions SET medium = 'screen_only' WHERE medium IS NULL")
    op.alter_column(
        "study_sessions",
        "medium",
        existing_type=sa.String(length=30),
        nullable=False,
    )
    op.drop_column("study_sessions", "work_block_type")
    op.drop_column("study_sessions", "post_energy_level")

    op.drop_constraint("ck_subjects_tracking_mode", "subjects", type_="check")
    op.drop_column("subjects", "tracking_mode")
