"""Línea de tiempo intra-sesión (`pause_events` JSONB NULL) en study_sessions (HU-017).

Revision ID: 0007_pause_events
Revises: 0006_session_pauses
Create Date: 2026-12-14
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0007_pause_events"
down_revision: str | Sequence[str] | None = "0006_session_pauses"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "study_sessions",
        sa.Column(
            "pause_events",
            postgresql.JSONB(astext_type=sa.Text()),
            nullable=True,
        ),
    )
    op.create_check_constraint(
        "ck_sessions_pause_events_array",
        "study_sessions",
        "pause_events IS NULL OR jsonb_typeof(pause_events) = 'array'",
    )


def downgrade() -> None:
    op.drop_constraint("ck_sessions_pause_events_array", "study_sessions", type_="check")
    op.drop_column("study_sessions", "pause_events")
