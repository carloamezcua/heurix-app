"""Medición de descansos intencionales, pausas y cierre real en study_sessions (HU-015).

Revision ID: 0006_session_pauses
Revises: 0005_gamification_mvp
Create Date: 2026-12-12
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0006_session_pauses"
down_revision: str | Sequence[str] | None = "0005_gamification_mvp"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "study_sessions",
        sa.Column("actual_end_time", sa.Time(), nullable=True),
    )
    op.add_column(
        "study_sessions",
        sa.Column("break_minutes", sa.Integer(), nullable=True),
    )
    op.add_column(
        "study_sessions",
        sa.Column("paused_minutes", sa.Integer(), nullable=True),
    )
    op.create_check_constraint(
        "ck_sessions_break_minutes_nonneg",
        "study_sessions",
        "break_minutes IS NULL OR break_minutes >= 0",
    )
    op.create_check_constraint(
        "ck_sessions_paused_minutes_nonneg",
        "study_sessions",
        "paused_minutes IS NULL OR paused_minutes >= 0",
    )


def downgrade() -> None:
    op.drop_constraint("ck_sessions_paused_minutes_nonneg", "study_sessions", type_="check")
    op.drop_constraint("ck_sessions_break_minutes_nonneg", "study_sessions", type_="check")
    op.drop_column("study_sessions", "paused_minutes")
    op.drop_column("study_sessions", "break_minutes")
    op.drop_column("study_sessions", "actual_end_time")
