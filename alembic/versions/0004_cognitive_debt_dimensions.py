"""Dimensiones cognitivas de Estudio: rol de IA y modalidad de procesamiento (HU-008).

Revision ID: 0004_cognitive_debt_dimensions
Revises: 0003_tags
Create Date: 2026-12-11
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa

revision: str = "0004_cognitive_debt_dimensions"
down_revision: str | Sequence[str] | None = "0003_tags"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "study_sessions",
        sa.Column("ai_design_mode", sa.String(length=30), nullable=True),
    )
    op.add_column(
        "study_sessions",
        sa.Column("processing_modality", sa.String(length=30), nullable=True),
    )
    op.create_check_constraint(
        "ck_sessions_ai_design_mode",
        "study_sessions",
        (
            "ai_design_mode IS NULL OR ai_design_mode IN ("
            "'sin_ia', 'tutor_andamiaje', 'co_disenador', "
            "'evaluador_socratico', 'generacion_automatica')"
        ),
    )
    op.create_check_constraint(
        "ck_sessions_processing_modality",
        "study_sessions",
        (
            "processing_modality IS NULL OR processing_modality IN ("
            "'extraccion_esforzada', 'reconocimiento_fluido', 'copia_pasiva')"
        ),
    )


def downgrade() -> None:
    op.drop_constraint("ck_sessions_processing_modality", "study_sessions", type_="check")
    op.drop_constraint("ck_sessions_ai_design_mode", "study_sessions", type_="check")
    op.drop_column("study_sessions", "processing_modality")
    op.drop_column("study_sessions", "ai_design_mode")
