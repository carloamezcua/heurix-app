"""Esquema inicial v1.0 (baseline: subjects, topics, study_sessions, session_applied_topics).

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-12-10
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0001_initial_schema"
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "subjects",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("context", sa.String(length=40), nullable=False),
        sa.Column(
            "color",
            sa.String(length=7),
            server_default=sa.text("'#6366f1'"),
            nullable=False,
        ),
        sa.Column("weekly_goal_hours", sa.Numeric(precision=5, scale=2, asdecimal=False), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("weekly_goal_hours > 0", name="ck_subjects_weekly_goal_hours_pos"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )

    op.create_table(
        "topics",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("parent_topic_id", sa.Integer(), nullable=True),
        sa.Column(
            "merged_aliases",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'[]'::jsonb"),
            nullable=False,
        ),
        sa.Column("target_exam_date", sa.Date(), nullable=True),
        sa.Column("last_reviewed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "estimated_stability_days",
            sa.Numeric(precision=7, scale=2, asdecimal=False),
            server_default=sa.text("2.0"),
            nullable=False,
        ),
        sa.Column(
            "empirical_difficulty",
            sa.Numeric(precision=4, scale=2, asdecimal=False),
            server_default=sa.text("0.50"),
            nullable=False,
        ),
        sa.Column("review_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("mastery_xp", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "mastery_tier",
            sa.String(length=20),
            server_default=sa.text("'Sin_Iniciar'"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "empirical_difficulty >= 0 AND empirical_difficulty <= 1",
            name="ck_topics_difficulty_range",
        ),
        sa.CheckConstraint("mastery_xp >= 0", name="ck_topics_mastery_xp_nonneg"),
        sa.CheckConstraint(
            "parent_topic_id IS NULL OR parent_topic_id <> id",
            name="ck_topics_not_self_parent",
        ),
        sa.CheckConstraint("review_count >= 0", name="ck_topics_review_count_nonneg"),
        sa.CheckConstraint("estimated_stability_days > 0", name="ck_topics_stability_pos"),
        sa.ForeignKeyConstraint(["parent_topic_id"], ["topics.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("subject_id", "name", name="uq_topics_subject_id_name"),
    )
    op.create_index("ix_topics_parent_topic_id", "topics", ["parent_topic_id"], unique=False)
    op.create_index("ix_topics_subject_id", "topics", ["subject_id"], unique=False)

    op.create_table(
        "study_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("subject_id", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=True),
        sa.Column("session_date", sa.Date(), nullable=False),
        sa.Column("start_time", sa.Time(), nullable=False),
        sa.Column("end_time", sa.Time(), nullable=False),
        sa.Column("duration_minutes", sa.Integer(), nullable=False),
        sa.Column("time_slot", sa.String(length=20), nullable=False),
        sa.Column("timer_mode", sa.String(length=30), nullable=False),
        sa.Column("breaks_taken", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("interruptions_count", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("energy_level", sa.Integer(), nullable=False),
        sa.Column("delayed_recall_check", sa.String(length=20), nullable=True),
        sa.Column(
            "days_since_last_touch",
            sa.Numeric(precision=7, scale=2, asdecimal=False),
            nullable=True,
        ),
        sa.Column(
            "was_in_optimal_window",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column("activities", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("medium", sa.String(length=30), nullable=False),
        sa.Column("ai_delegation_level", sa.Integer(), nullable=False),
        sa.Column("perceived_effort", sa.String(length=20), nullable=False),
        sa.Column("daily_sequence_type", sa.String(length=35), nullable=False),
        sa.Column(
            "same_topic_daily_block_index",
            sa.Integer(),
            server_default=sa.text("1"),
            nullable=False,
        ),
        sa.Column("progress_layer", sa.String(length=35), nullable=False),
        sa.Column("avatar_xp_earned", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("mastery_xp_earned", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "experimental_modules",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint(
            "ai_delegation_level >= 0 AND ai_delegation_level <= 3",
            name="ck_sessions_ai_level_range",
        ),
        sa.CheckConstraint("avatar_xp_earned >= 0", name="ck_sessions_avatar_xp_nonneg"),
        sa.CheckConstraint("same_topic_daily_block_index >= 1", name="ck_sessions_block_index_pos"),
        sa.CheckConstraint("breaks_taken >= 0", name="ck_sessions_breaks_nonneg"),
        sa.CheckConstraint("duration_minutes > 0", name="ck_sessions_duration_pos"),
        sa.CheckConstraint(
            "energy_level >= 1 AND energy_level <= 5",
            name="ck_sessions_energy_range",
        ),
        sa.CheckConstraint("interruptions_count >= 0", name="ck_sessions_interruptions_nonneg"),
        sa.CheckConstraint("mastery_xp_earned >= 0", name="ck_sessions_mastery_xp_nonneg"),
        sa.ForeignKeyConstraint(["subject_id"], ["subjects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_study_sessions_session_date", "study_sessions", ["session_date"], unique=False)
    op.create_index("ix_study_sessions_subject_id", "study_sessions", ["subject_id"], unique=False)
    op.create_index("ix_study_sessions_topic_id", "study_sessions", ["topic_id"], unique=False)

    op.create_table(
        "session_applied_topics",
        sa.Column("session_id", sa.Integer(), nullable=False),
        sa.Column("topic_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["session_id"], ["study_sessions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("session_id", "topic_id"),
    )
    op.create_index(
        "ix_session_applied_topics_topic_id",
        "session_applied_topics",
        ["topic_id"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index("ix_session_applied_topics_topic_id", table_name="session_applied_topics")
    op.drop_table("session_applied_topics")

    op.drop_index("ix_study_sessions_topic_id", table_name="study_sessions")
    op.drop_index("ix_study_sessions_subject_id", table_name="study_sessions")
    op.drop_index("ix_study_sessions_session_date", table_name="study_sessions")
    op.drop_table("study_sessions")

    op.drop_index("ix_topics_subject_id", table_name="topics")
    op.drop_index("ix_topics_parent_topic_id", table_name="topics")
    op.drop_table("topics")

    op.drop_table("subjects")
