"""Carga inicial idempotente de datos de muestra para Heurix.

Lee `data/seed_example.json` y delega validación, persistencia de sesiones,
etiquetas, transferencias y recálculo cronológico DSR/XP en `session_service`
y `recalculation`, evitando duplicar lógica de negocio.
"""

from __future__ import annotations

from datetime import date, time, timedelta
import json
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import SessionLocal
from app.domain import (
    ActivityType,
    AiDesignMode,
    DelayedRecallCheck,
    PerceivedEffort,
    ProcessingModality,
    StudyMedium,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
)
from app.models import Subject, Topic
from app.schemas import PauseEventSchema, SessionActivity, SessionCreate
from app.services.gamification_service import (
    ensure_gamification_bootstrap,
    sync_all_gamification,
)
from app.services.recalculation import recalculate_affected_state
from app.services.session_service import create_session_record
from app.time_utils import now_local, today_local

SEED_FILE = Path(__file__).resolve().parent.parent / "data" / "seed_example.json"


def _parse_hhmm(value: str) -> time:
    hour_str, min_str = value.split(":", 1)
    return time(int(hour_str), int(min_str))


def seed_database(db: Session, seed_path: Path = SEED_FILE) -> bool:
    """Puebla la base de datos si `subjects` está vacía. Devuelve True si insertó datos."""
    already_seeded = db.scalar(select(Subject.id).limit(1)) is not None
    if already_seeded:
        return False

    if not seed_path.exists():
        return False

    raw = json.loads(seed_path.read_text(encoding="utf-8-sig"))
    today_ref = today_local()

    # 1. Materias / Proyectos
    subjects_by_name: dict[str, Subject] = {}
    for item in raw.get("subjects", []):
        subject = Subject(
            name=item["name"],
            context=item["context"],
            tracking_mode=item.get("tracking_mode", "study"),
            color=item["color"],
            weekly_goal_hours=float(item["weekly_goal_hours"]),
        )
        db.add(subject)
        subjects_by_name[subject.name] = subject
    db.flush()

    # 2. Temas / Hitos (en orden para resolver parent_topic_id)
    topics_by_key: dict[tuple[str, str], Topic] = {}
    topics_by_name: dict[str, Topic] = {}
    for item in raw.get("topics", []):
        subject = subjects_by_name[item["subject"]]
        parent_name = item.get("parent_topic")
        parent_id = (
            topics_by_key[(item["subject"], parent_name)].id
            if parent_name and (item["subject"], parent_name) in topics_by_key
            else None
        )
        exam_offset = item.get("target_exam_days_ahead")
        target_exam_date = (
            today_ref + timedelta(days=int(exam_offset)) if exam_offset is not None else None
        )

        topic = Topic(
            subject_id=subject.id,
            name=item["name"],
            parent_topic_id=parent_id,
            merged_aliases=list(item.get("merged_aliases", [])),
            target_exam_date=target_exam_date,
        )
        db.add(topic)
        db.flush()
        topics_by_key[(item["subject"], topic.name)] = topic
        topics_by_name[topic.name] = topic

    # 3. Sesiones en orden cronológico delegadas a session_service + recálculo único en lote
    raw_sessions = sorted(
        raw.get("sessions", []),
        key=lambda s: (-int(s["days_ago"]), s["start_time"]),
    )
    affected_dates: set[date] = set()
    affected_topic_ids: set[int] = set()

    for item in raw_sessions:
        subject = subjects_by_name[item["subject"]]
        topic_name = item.get("topic")
        session_topic: Topic | None = (
            topics_by_key[(item["subject"], topic_name)] if topic_name else None
        )
        topic_id = session_topic.id if session_topic is not None else None

        tracking_mode = TrackingMode(subject.tracking_mode)
        activities: list[SessionActivity] = (
            [WorkActivityType(a) for a in item["activities"]]
            if tracking_mode == TrackingMode.WORK
            else [ActivityType(a) for a in item["activities"]]
        )
        applied_topic_ids = [
            topics_by_name[name].id
            for name in item.get("applied_topics", [])
            if name in topics_by_name and topics_by_name[name].id != topic_id
        ]

        session_date = today_ref - timedelta(days=int(item["days_ago"]))
        payload = SessionCreate(
            subject_id=subject.id,
            topic_id=topic_id,
            session_date=session_date,
            start_time=_parse_hhmm(item["start_time"]),
            end_time=_parse_hhmm(item["end_time"]),
            actual_end_time=(
                _parse_hhmm(item["actual_end_time"])
                if item.get("actual_end_time") is not None
                else None
            ),
            timer_mode=TimerMode(item["timer_mode"]),
            breaks_taken=int(item.get("breaks_taken", 0)),
            break_minutes=(
                int(item["break_minutes"])
                if item.get("break_minutes") is not None
                else None
            ),
            paused_minutes=(
                int(item["paused_minutes"])
                if item.get("paused_minutes") is not None
                else None
            ),
            pause_events=(
                [PauseEventSchema(**ev) for ev in item["pause_events"]]
                if item.get("pause_events") is not None
                else None
            ),
            interruptions_count=int(item.get("interruptions_count", 0)),
            energy_level=int(item["energy_level"]),
            post_energy_level=(
                int(item["post_energy_level"])
                if item.get("post_energy_level") is not None
                else None
            ),
            work_block_type=(
                WorkBlockType(item["work_block_type"])
                if item.get("work_block_type") is not None
                else None
            ),
            delayed_recall_check=(
                DelayedRecallCheck(item["delayed_recall_check"])
                if item.get("delayed_recall_check") is not None
                else None
            ),
            activities=activities,
            medium=(
                StudyMedium(item["medium"])
                if tracking_mode == TrackingMode.STUDY and item.get("medium") is not None
                else None
            ),
            ai_delegation_level=int(item["ai_delegation_level"]),
            ai_design_mode=(
                AiDesignMode(item["ai_design_mode"])
                if tracking_mode == TrackingMode.STUDY and item.get("ai_design_mode") is not None
                else None
            ),
            processing_modality=(
                ProcessingModality(item["processing_modality"])
                if tracking_mode == TrackingMode.STUDY
                and item.get("processing_modality") is not None
                else None
            ),
            perceived_effort=PerceivedEffort(item["perceived_effort"]),
            applied_topic_ids=applied_topic_ids,
            tags=list(item.get("tags", [])),
            notes=item.get("notes"),
            experimental_modules={},
        )

        _, touched_topics = create_session_record(
            db,
            payload,
            commit=False,
            recalculate=False,
        )
        affected_dates.add(session_date)
        affected_topic_ids.update(touched_topics)

    recalculate_affected_state(
        db,
        affected_dates=affected_dates,
        affected_topic_ids=affected_topic_ids,
    )
    profile = ensure_gamification_bootstrap(db, commit=False, sync_history=False)
    sync_all_gamification(db, commit=False, _already_bootstrapped=True)
    profile.history_synced_at = now_local()
    db.commit()
    return True


def bootstrap_gamification() -> None:
    """Inicializa catálogo, perfil y backfill único (siempre activo, incluso con AUTO_SEED=false)."""
    db = SessionLocal()
    try:
        ensure_gamification_bootstrap(db, commit=True, sync_history=True)
    finally:
        db.close()


def seed_initial_data() -> bool:
    """Punto de entrada seguro para el lifespan de FastAPI (respeta AUTO_SEED)."""
    settings = get_settings()
    if not settings.auto_seed:
        return False

    db = SessionLocal()
    try:
        return seed_database(db)
    finally:
        db.close()
