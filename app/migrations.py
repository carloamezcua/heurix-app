"""Utilidad programática para ejecutar migraciones Alembic al arrancar la app."""

from __future__ import annotations

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect
from sqlalchemy.engine import Engine

from app.database import engine as default_engine

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BASELINE_REVISION = "0001_initial_schema"
LEGACY_V1_TABLES = frozenset(
    {"subjects", "topics", "study_sessions", "session_applied_topics"}
)


def build_alembic_config() -> Config:
    """Construye la configuración de Alembic independientemente del directorio actual."""
    cfg = Config(str(PROJECT_ROOT / "alembic.ini"))
    cfg.set_main_option("script_location", str(PROJECT_ROOT / "alembic"))
    return cfg


def run_migrations(bind_engine: Engine | None = None) -> None:
    """Actualiza la base de datos a `head` preservando datos de instalaciones v1.0 previas.

    - En bases nuevas (vacías): ejecuta todas las migraciones desde `0001_initial_schema`.
    - En bases existentes creadas por `create_all()` sin `alembic_version`: sella la
      versión base (`stamp`) sin tocar datos y luego aplica migraciones pendientes.
    - En bases ya gestionadas por Alembic: aplica únicamente las revisiones nuevas.
    """
    target_engine = bind_engine or default_engine
    cfg = build_alembic_config()
    if bind_engine is not None:
        cfg.attributes["engine"] = bind_engine

    existing_tables = set(inspect(target_engine).get_table_names())
    if "alembic_version" not in existing_tables and LEGACY_V1_TABLES.issubset(existing_tables):
        command.stamp(cfg, BASELINE_REVISION)

    command.upgrade(cfg, "head")
