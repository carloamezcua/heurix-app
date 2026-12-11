"""Endpoints REST para Sesiones (Estudio y Trabajo), previsualización y exportación CSV."""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime, time, timezone
import io

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, or_, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.domain import (
    TRANSFER_MASTERY_XP_BONUS,
    ActivityType,
    DailySequenceType,
    DelayedRecallCheck,
    PerceivedEffort,
    ProgressLayer,
    StudyMedium,
    SubjectContext,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
    apply_transfer_boost,
    calculate_duration_minutes,
    calculate_session_xp,
    calculate_work_session_xp,
    classify_daily_sequence,
    classify_progress_layer,
    classify_work_progress_layer,
    determine_mastery_tier,
    determine_time_slot,
    is_in_optimal_window,
    normalize_tag_slug,
    suggest_work_block_type,
    update_topic_memory_state,
)
from app.models import SessionAppliedTopic, SessionTag, StudySession, Subject, Tag, Topic
from app.schemas import (
    AppliedTopicBrief,
    SessionActivity,
    SessionCreate,
    SessionPreviewRequest,
    SessionPreviewResponse,
    SessionResponse,
    SessionUpdate,
    TagBrief,
)

router = APIRouter(prefix="/api/sessions", tags=["Sesiones"])

CONTEXTS_REQUIRING_TOPIC = (SubjectContext.ESCUELA, SubjectContext.CERTIFICACION)
STUDY_ACTIVITY_VALUES = frozenset(a.value for a in ActivityType)
WORK_ACTIVITY_VALUES = frozenset(a.value for a in WorkActivityType)


@dataclass(frozen=True, slots=True)
class _DerivedSessionMetrics:
    tracking_mode: TrackingMode
    work_block_type: WorkBlockType | None
    duration_minutes: int
    time_slot: str
    daily_sequence_type: DailySequenceType
    same_topic_daily_block_index: int
    progress_layer: ProgressLayer
    days_since_last_touch: float | None
    was_in_optimal_window: bool
    avatar_xp_earned: int
    mastery_xp_earned: int
    session_dt: datetime


def _parse_activity(raw: str) -> SessionActivity:
    if raw in WORK_ACTIVITY_VALUES:
        return WorkActivityType(raw)
    return ActivityType(raw)


def _validate_mode_specific_inputs(
    tracking_mode: TrackingMode,
    activities: list[SessionActivity],
    medium: StudyMedium | None,
) -> tuple[list[SessionActivity], StudyMedium | None]:
    raw_values = [a.value for a in activities]
    if tracking_mode == TrackingMode.STUDY:
        if any(val not in STUDY_ACTIVITY_VALUES for val in raw_values):
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Las actividades seleccionadas corresponden a modo Trabajo, no a Estudio.",
            )
        if medium is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El campo medium es obligatorio para sesiones en modo Estudio.",
            )
        return [ActivityType(val) for val in raw_values], medium

    if any(val not in WORK_ACTIVITY_VALUES for val in raw_values):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Las actividades seleccionadas corresponden a modo Estudio, no a Trabajo.",
        )
    return [WorkActivityType(val) for val in raw_values], None


def _normalize_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _validate_subject_and_topic(
    db: Session,
    subject_id: int,
    topic_id: int | None,
    *,
    require_topic_by_context: bool = True,
) -> tuple[Subject, Topic | None]:
    subject = db.get(Subject, subject_id)
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la materia con id={subject_id}.",
        )

    context = SubjectContext(subject.context)
    tracking_mode = TrackingMode(subject.tracking_mode)
    if (
        require_topic_by_context
        and tracking_mode == TrackingMode.STUDY
        and context in CONTEXTS_REQUIRING_TOPIC
        and topic_id is None
    ):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=(
                f"El campo topic_id es obligatorio para materias con contexto '{context.value}'."
            ),
        )

    topic: Topic | None = None
    if topic_id is not None:
        topic = db.get(Topic, topic_id)
        if topic is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"No existe el tema con id={topic_id}.",
            )
        if topic.subject_id != subject_id:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El tema seleccionado no pertenece a la materia indicada.",
            )

    return subject, topic


def _resolve_applied_topics(
    db: Session,
    applied_topic_ids: list[int],
    primary_topic_id: int | None,
) -> list[Topic]:
    if not applied_topic_ids:
        return []
    if primary_topic_id is not None and primary_topic_id in applied_topic_ids:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Un tema no puede enlazarse a sí mismo en applied_topic_ids.",
        )

    topics = list(
        db.scalars(
            select(Topic)
            .options(selectinload(Topic.subject))
            .where(Topic.id.in_(applied_topic_ids))
        ).all()
    )
    found_by_id = {topic.id: topic for topic in topics}
    missing = [tid for tid in applied_topic_ids if tid not in found_by_id]
    if missing:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existen los temas aplicados con id={missing}.",
        )
    return [found_by_id[tid] for tid in applied_topic_ids]


def _compute_derived_metrics(
    db: Session,
    *,
    subject_id: int,
    tracking_mode: TrackingMode,
    topic: Topic | None,
    session_date: date,
    start_time: time,
    end_time: time,
    timer_mode: TimerMode,
    interruptions_count: int = 0,
    work_block_type: WorkBlockType | None = None,
    post_energy_level: int | None = None,
    delayed_recall_check: DelayedRecallCheck | None,
    activities: list[SessionActivity],
    medium: StudyMedium | None,
    ai_delegation_level: int,
    perceived_effort: PerceivedEffort | None,
    applied_topics_count: int,
    exclude_session_id: int | None = None,
) -> _DerivedSessionMetrics:
    try:
        duration_minutes = calculate_duration_minutes(start_time, end_time)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc

    time_slot = determine_time_slot(start_time)
    session_dt = datetime.combine(session_date, start_time, tzinfo=timezone.utc)

    # Contexto del mismo día para secuencia, anti-cramming y tope de fatiga (~4 h/día)
    day_stmt = select(StudySession).where(StudySession.session_date == session_date)
    if exclude_session_id is not None:
        day_stmt = day_stmt.where(StudySession.id != exclude_session_id)
    day_sessions = list(db.scalars(day_stmt).all())

    day_entries = [(s.subject_id, s.topic_id) for s in day_sessions]
    topic_id = topic.id if topic is not None else None
    daily_sequence_type = classify_daily_sequence(day_entries, subject_id, topic_id)

    same_topic_count = (
        sum(1 for s in day_sessions if s.topic_id == topic_id) if topic_id is not None else 0
    )
    same_topic_daily_block_index = same_topic_count + 1
    prior_daily_minutes = sum(s.duration_minutes for s in day_sessions)

    if tracking_mode == TrackingMode.WORK:
        resolved_block = work_block_type or suggest_work_block_type(
            interruptions_count=interruptions_count,
            duration_minutes=duration_minutes,
        )
        progress_layer = classify_work_progress_layer(resolved_block)
        work_activities = [WorkActivityType(a.value) for a in activities]
        xp_result = calculate_work_session_xp(
            duration_minutes=duration_minutes,
            timer_mode=timer_mode,
            activities=work_activities,
            work_block_type=resolved_block,
            ai_delegation_level=ai_delegation_level,
            applied_topics_count=applied_topics_count,
            prior_daily_minutes=prior_daily_minutes,
            perceived_effort=perceived_effort,
            interruptions_count=interruptions_count,
            post_energy_level=post_energy_level,
        )
        return _DerivedSessionMetrics(
            tracking_mode=tracking_mode,
            work_block_type=resolved_block,
            duration_minutes=duration_minutes,
            time_slot=time_slot,
            daily_sequence_type=daily_sequence_type,
            same_topic_daily_block_index=same_topic_daily_block_index,
            progress_layer=progress_layer,
            days_since_last_touch=None,
            was_in_optimal_window=False,
            avatar_xp_earned=xp_result.avatar_xp_earned,
            mastery_xp_earned=0,
            session_dt=session_dt,
        )

    assert medium is not None
    study_activities = [ActivityType(a.value) for a in activities]
    interleaved_already_awarded = any(
        s.daily_sequence_type == DailySequenceType.INTERLEAVED_RELATED.value
        for s in day_sessions
    )
    progress_layer = classify_progress_layer(study_activities, ai_delegation_level)

    # Accesibilidad y ventana óptima según último contacto del tema
    days_since_last_touch: float | None = None
    was_in_optimal = False
    if topic is not None and topic.last_reviewed_at is not None:
        last_reviewed = _normalize_utc(topic.last_reviewed_at)
        assert last_reviewed is not None
        delta_days = max(0.0, round((session_dt - last_reviewed).total_seconds() / 86400.0, 2))
        days_since_last_touch = delta_days
        was_in_optimal = is_in_optimal_window(
            days_since_last_touch=delta_days,
            stability_days=topic.estimated_stability_days,
            target_exam_date=topic.target_exam_date,
            reference_date=session_date,
        )

    xp_result = calculate_session_xp(
        duration_minutes=duration_minutes,
        timer_mode=timer_mode,
        activities=study_activities,
        medium=medium,
        ai_delegation_level=ai_delegation_level,
        delayed_recall_check=delayed_recall_check,
        was_in_optimal_window=was_in_optimal,
        daily_sequence_type=daily_sequence_type,
        same_topic_daily_block_index=same_topic_daily_block_index,
        applied_topics_count=applied_topics_count,
        prior_daily_minutes=prior_daily_minutes,
        interleaved_bonus_already_awarded_today=interleaved_already_awarded,
        perceived_effort=perceived_effort,
    )

    return _DerivedSessionMetrics(
        tracking_mode=tracking_mode,
        work_block_type=None,
        duration_minutes=duration_minutes,
        time_slot=time_slot,
        daily_sequence_type=daily_sequence_type,
        same_topic_daily_block_index=same_topic_daily_block_index,
        progress_layer=progress_layer,
        days_since_last_touch=days_since_last_touch,
        was_in_optimal_window=was_in_optimal,
        avatar_xp_earned=xp_result.avatar_xp_earned,
        mastery_xp_earned=xp_result.mastery_xp_earned,
        session_dt=session_dt,
    )


def _resolve_or_create_tags(db: Session, raw_tags: list[str]) -> list[Tag]:
    """Resuelve o crea etiquetas por slug normalizado (evita fragmentación léxica)."""
    if not raw_tags:
        return []
    slugs = list(dict.fromkeys(normalize_tag_slug(t) for t in raw_tags))
    existing = list(db.scalars(select(Tag).where(Tag.slug.in_(slugs))).all())
    by_slug = {tag.slug: tag for tag in existing}
    resolved: list[Tag] = []
    for slug in slugs:
        tag = by_slug.get(slug)
        if tag is None:
            tag = Tag(name=slug, slug=slug)
            db.add(tag)
            db.flush()
            by_slug[slug] = tag
        resolved.append(tag)
    return resolved


def _session_query_with_relations():
    return select(StudySession).options(
        selectinload(StudySession.subject),
        selectinload(StudySession.topic),
        selectinload(StudySession.applied_topics)
        .selectinload(SessionAppliedTopic.topic)
        .selectinload(Topic.subject),
        selectinload(StudySession.session_tags).selectinload(SessionTag.tag),
    )


def _apply_session_filters(
    stmt,
    *,
    subject_id: int | None,
    topic_id: int | None,
    context: SubjectContext | None,
    tracking_mode: TrackingMode | None,
    tag: str | None,
    ai_delegation_level: int | None,
    medium: StudyMedium | None,
    progress_layer: ProgressLayer | None,
    date_from: date | None,
    date_to: date | None,
    search: str | None,
):
    joined_subject = False
    joined_topic = False

    if subject_id is not None:
        stmt = stmt.where(StudySession.subject_id == subject_id)
    if topic_id is not None:
        stmt = stmt.where(StudySession.topic_id == topic_id)
    if context is not None:
        stmt = stmt.join(Subject, StudySession.subject_id == Subject.id)
        joined_subject = True
        stmt = stmt.where(Subject.context == context.value)
    if tracking_mode is not None:
        if not joined_subject:
            stmt = stmt.join(Subject, StudySession.subject_id == Subject.id)
            joined_subject = True
        stmt = stmt.where(Subject.tracking_mode == tracking_mode.value)
    if tag is not None and tag.strip():
        try:
            tag_slug = normalize_tag_slug(tag)
        except ValueError:
            tag_slug = ""
        stmt = (
            stmt.join(SessionTag, SessionTag.session_id == StudySession.id)
            .join(Tag, SessionTag.tag_id == Tag.id)
            .where(Tag.slug == tag_slug)
        )
    if ai_delegation_level is not None:
        stmt = stmt.where(StudySession.ai_delegation_level == ai_delegation_level)
    if medium is not None:
        stmt = stmt.where(StudySession.medium == medium.value)
    if progress_layer is not None:
        stmt = stmt.where(StudySession.progress_layer == progress_layer.value)
    if date_from is not None:
        stmt = stmt.where(StudySession.session_date >= date_from)
    if date_to is not None:
        stmt = stmt.where(StudySession.session_date <= date_to)
    if search is not None and search.strip():
        pattern = f"%{search.strip()}%"
        if not joined_subject:
            stmt = stmt.join(Subject, StudySession.subject_id == Subject.id)
        if not joined_topic:
            stmt = stmt.outerjoin(Topic, StudySession.topic_id == Topic.id)
        stmt = stmt.where(
            or_(
                StudySession.notes.ilike(pattern),
                Subject.name.ilike(pattern),
                Topic.name.ilike(pattern),
            )
        )

    return stmt.order_by(
        StudySession.session_date.desc(),
        StudySession.start_time.desc(),
        StudySession.id.desc(),
    )


def build_session_response(session: StudySession) -> SessionResponse:
    """Construye la respuesta enriquecida de una sesión con materia, tema y transferencias."""
    applied_briefs = [
        AppliedTopicBrief(
            id=link.topic.id,
            name=link.topic.name,
            subject_id=link.topic.subject_id,
            subject_name=link.topic.subject.name if link.topic.subject is not None else None,
        )
        for link in session.applied_topics
        if link.topic is not None
    ]

    tag_briefs = sorted(
        [
            TagBrief(
                id=link.tag.id,
                name=link.tag.name,
                slug=link.tag.slug,
                color=link.tag.color,
            )
            for link in session.session_tags
            if link.tag is not None
        ],
        key=lambda t: t.slug,
    )

    energy_delta = (
        session.post_energy_level - session.energy_level
        if session.post_energy_level is not None
        else None
    )

    return SessionResponse(
        id=session.id,
        subject_id=session.subject_id,
        subject_name=session.subject.name if session.subject is not None else None,
        subject_context=(
            SubjectContext(session.subject.context) if session.subject is not None else None
        ),
        subject_tracking_mode=(
            TrackingMode(session.subject.tracking_mode) if session.subject is not None else None
        ),
        subject_color=session.subject.color if session.subject is not None else None,
        topic_id=session.topic_id,
        topic_name=session.topic.name if session.topic is not None else None,
        session_date=session.session_date,
        start_time=session.start_time,
        end_time=session.end_time,
        duration_minutes=session.duration_minutes,
        time_slot=session.time_slot,
        timer_mode=TimerMode(session.timer_mode),
        breaks_taken=session.breaks_taken,
        interruptions_count=session.interruptions_count,
        energy_level=session.energy_level,
        post_energy_level=session.post_energy_level,
        energy_delta=energy_delta,
        work_block_type=(
            WorkBlockType(session.work_block_type)
            if session.work_block_type is not None
            else None
        ),
        delayed_recall_check=(
            DelayedRecallCheck(session.delayed_recall_check)
            if session.delayed_recall_check is not None
            else None
        ),
        days_since_last_touch=session.days_since_last_touch,
        was_in_optimal_window=session.was_in_optimal_window,
        activities=[_parse_activity(a) for a in session.activities],
        medium=StudyMedium(session.medium) if session.medium is not None else None,
        ai_delegation_level=session.ai_delegation_level,
        perceived_effort=PerceivedEffort(session.perceived_effort),
        daily_sequence_type=DailySequenceType(session.daily_sequence_type),
        same_topic_daily_block_index=session.same_topic_daily_block_index,
        progress_layer=ProgressLayer(session.progress_layer),
        avatar_xp_earned=session.avatar_xp_earned,
        mastery_xp_earned=session.mastery_xp_earned,
        notes=session.notes,
        experimental_modules=dict(session.experimental_modules or {}),
        applied_topics=applied_briefs,
        tags=tag_briefs,
        created_at=session.created_at,
    )


@router.get("", response_model=list[SessionResponse])
def list_sessions(
    subject_id: int | None = Query(default=None, ge=1),
    topic_id: int | None = Query(default=None, ge=1),
    context: SubjectContext | None = Query(default=None),
    tracking_mode: TrackingMode | None = Query(default=None),
    tag: str | None = Query(default=None),
    ai_delegation_level: int | None = Query(default=None, ge=0, le=3),
    medium: StudyMedium | None = Query(default=None),
    progress_layer: ProgressLayer | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[SessionResponse]:
    """Lista sesiones ordenadas descendentemente con filtros combinables."""
    stmt = _apply_session_filters(
        _session_query_with_relations(),
        subject_id=subject_id,
        topic_id=topic_id,
        context=context,
        tracking_mode=tracking_mode,
        tag=tag,
        ai_delegation_level=ai_delegation_level,
        medium=medium,
        progress_layer=progress_layer,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    sessions = list(db.scalars(stmt).all())
    return [build_session_response(item) for item in sessions]


@router.post("/preview", response_model=SessionPreviewResponse)
def preview_session(
    payload: SessionPreviewRequest,
    db: Session = Depends(get_db),
) -> SessionPreviewResponse:
    """Calcula derivados de dominio y XP sin persistir en PostgreSQL."""
    subject, topic = _validate_subject_and_topic(
        db,
        payload.subject_id,
        payload.topic_id,
        require_topic_by_context=False,
    )
    tracking_mode = TrackingMode(subject.tracking_mode)
    validated_activities, validated_medium = _validate_mode_specific_inputs(
        tracking_mode,
        payload.activities,
        payload.medium,
    )
    applied_topics = _resolve_applied_topics(db, payload.applied_topic_ids, payload.topic_id)
    effective_recall = payload.delayed_recall_check if tracking_mode == TrackingMode.STUDY else None

    derived = _compute_derived_metrics(
        db,
        subject_id=payload.subject_id,
        tracking_mode=tracking_mode,
        topic=topic,
        session_date=payload.session_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        timer_mode=payload.timer_mode,
        interruptions_count=payload.interruptions_count,
        work_block_type=payload.work_block_type,
        delayed_recall_check=effective_recall,
        activities=validated_activities,
        medium=validated_medium,
        ai_delegation_level=payload.ai_delegation_level,
        perceived_effort=payload.perceived_effort,
        applied_topics_count=len(applied_topics),
    )

    return SessionPreviewResponse(
        tracking_mode=derived.tracking_mode,
        work_block_type=derived.work_block_type,
        duration_minutes=derived.duration_minutes,
        time_slot=derived.time_slot,
        daily_sequence_type=derived.daily_sequence_type,
        same_topic_daily_block_index=derived.same_topic_daily_block_index,
        progress_layer=derived.progress_layer,
        days_since_last_touch=derived.days_since_last_touch,
        was_in_optimal_window=derived.was_in_optimal_window,
        avatar_xp_earned=derived.avatar_xp_earned,
        mastery_xp_earned=derived.mastery_xp_earned,
    )


@router.get("/export/csv")
def export_sessions_csv(
    subject_id: int | None = Query(default=None, ge=1),
    topic_id: int | None = Query(default=None, ge=1),
    context: SubjectContext | None = Query(default=None),
    tracking_mode: TrackingMode | None = Query(default=None),
    tag: str | None = Query(default=None),
    ai_delegation_level: int | None = Query(default=None, ge=0, le=3),
    medium: StudyMedium | None = Query(default=None),
    progress_layer: ProgressLayer | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Response:
    """Exporta sesiones filtradas en CSV UTF-8 con BOM compatible con Excel."""
    stmt = _apply_session_filters(
        _session_query_with_relations(),
        subject_id=subject_id,
        topic_id=topic_id,
        context=context,
        tracking_mode=tracking_mode,
        tag=tag,
        ai_delegation_level=ai_delegation_level,
        medium=medium,
        progress_layer=progress_layer,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    sessions = list(db.scalars(stmt).all())

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "fecha",
            "hora_inicio",
            "hora_fin",
            "duracion_min",
            "franja",
            "modo_seguimiento",
            "contexto",
            "materia_proyecto",
            "tema_hito",
            "modo_temporizador",
            "tipo_bloque_trabajo",
            "descansos",
            "interrupciones",
            "energia_inicial",
            "energia_final",
            "chequeo_recuerdo",
            "dias_desde_ultimo_contacto",
            "ventana_optima",
            "actividades",
            "etiquetas",
            "soporte",
            "nivel_ia",
            "esfuerzo_percibido",
            "secuencia_diaria",
            "bloque_diario_tema",
            "capa_progreso",
            "avatar_xp",
            "mastery_xp",
            "temas_aplicados",
            "notas",
        ]
    )

    for s in sessions:
        applied_names = "; ".join(
            link.topic.name for link in s.applied_topics if link.topic is not None
        )
        tag_slugs = "; ".join(
            sorted(link.tag.slug for link in s.session_tags if link.tag is not None)
        )
        writer.writerow(
            [
                s.id,
                s.session_date.isoformat(),
                s.start_time.strftime("%H:%M"),
                s.end_time.strftime("%H:%M"),
                s.duration_minutes,
                s.time_slot,
                s.subject.tracking_mode if s.subject is not None else "study",
                s.subject.context if s.subject is not None else "",
                s.subject.name if s.subject is not None else "",
                s.topic.name if s.topic is not None else "",
                s.timer_mode,
                s.work_block_type or "",
                s.breaks_taken,
                s.interruptions_count,
                s.energy_level,
                s.post_energy_level if s.post_energy_level is not None else "",
                s.delayed_recall_check or "",
                s.days_since_last_touch if s.days_since_last_touch is not None else "",
                "si" if s.was_in_optimal_window else "no",
                "; ".join(s.activities or []),
                tag_slugs,
                s.medium or "",
                s.ai_delegation_level,
                s.perceived_effort,
                s.daily_sequence_type,
                s.same_topic_daily_block_index,
                s.progress_layer,
                s.avatar_xp_earned,
                s.mastery_xp_earned,
                applied_names,
                s.notes or "",
            ]
        )

    csv_bytes = buffer.getvalue().encode("utf-8-sig")
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="heurix_sessions.csv"'},
    )


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)) -> SessionResponse:
    """Registra una sesión (Estudio o Trabajo) en una transacción ACID."""
    subject, topic = _validate_subject_and_topic(
        db,
        payload.subject_id,
        payload.topic_id,
        require_topic_by_context=True,
    )
    tracking_mode = TrackingMode(subject.tracking_mode)
    validated_activities, validated_medium = _validate_mode_specific_inputs(
        tracking_mode,
        payload.activities,
        payload.medium,
    )
    applied_topics = _resolve_applied_topics(db, payload.applied_topic_ids, payload.topic_id)
    effective_recall = payload.delayed_recall_check if tracking_mode == TrackingMode.STUDY else None

    derived = _compute_derived_metrics(
        db,
        subject_id=payload.subject_id,
        tracking_mode=tracking_mode,
        topic=topic,
        session_date=payload.session_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        timer_mode=payload.timer_mode,
        interruptions_count=payload.interruptions_count,
        work_block_type=payload.work_block_type,
        post_energy_level=payload.post_energy_level,
        delayed_recall_check=effective_recall,
        activities=validated_activities,
        medium=validated_medium,
        ai_delegation_level=payload.ai_delegation_level,
        perceived_effort=payload.perceived_effort,
        applied_topics_count=len(applied_topics),
    )

    session = StudySession(
        subject_id=payload.subject_id,
        topic_id=payload.topic_id,
        session_date=payload.session_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        duration_minutes=derived.duration_minutes,
        time_slot=derived.time_slot,
        timer_mode=payload.timer_mode.value,
        breaks_taken=payload.breaks_taken,
        interruptions_count=payload.interruptions_count,
        energy_level=payload.energy_level,
        post_energy_level=payload.post_energy_level,
        work_block_type=(
            derived.work_block_type.value if derived.work_block_type is not None else None
        ),
        delayed_recall_check=(
            effective_recall.value if effective_recall is not None else None
        ),
        days_since_last_touch=derived.days_since_last_touch,
        was_in_optimal_window=derived.was_in_optimal_window,
        activities=[a.value for a in validated_activities],
        medium=validated_medium.value if validated_medium is not None else None,
        ai_delegation_level=payload.ai_delegation_level,
        perceived_effort=payload.perceived_effort.value,
        daily_sequence_type=derived.daily_sequence_type.value,
        same_topic_daily_block_index=derived.same_topic_daily_block_index,
        progress_layer=derived.progress_layer.value,
        avatar_xp_earned=derived.avatar_xp_earned,
        mastery_xp_earned=derived.mastery_xp_earned,
        notes=payload.notes,
        experimental_modules=dict(payload.experimental_modules),
    )
    db.add(session)
    db.flush()

    for tag_obj in _resolve_or_create_tags(db, payload.tags):
        db.add(SessionTag(session_id=session.id, tag_id=tag_obj.id))

    # Transferencia Aplicada: enlazar y otorgar salto DSR solo a temas de modo Estudio
    for applied_topic in applied_topics:
        db.add(SessionAppliedTopic(session_id=session.id, topic_id=applied_topic.id))
        if (
            applied_topic.subject is None
            or applied_topic.subject.tracking_mode == TrackingMode.STUDY.value
        ):
            boosted = apply_transfer_boost(
                stability_days=applied_topic.estimated_stability_days,
                difficulty=applied_topic.empirical_difficulty,
            )
            applied_topic.estimated_stability_days = boosted.stability_days
            applied_topic.empirical_difficulty = boosted.difficulty
            applied_topic.mastery_xp += TRANSFER_MASTERY_XP_BONUS
            applied_topic.mastery_tier = determine_mastery_tier(
                stability_days=applied_topic.estimated_stability_days,
                review_count=applied_topic.review_count,
                mastery_xp=applied_topic.mastery_xp,
            ).value

    # Actualizar estado DSR y Maestría únicamente en modo Estudio
    if tracking_mode == TrackingMode.STUDY and topic is not None:
        new_memory = update_topic_memory_state(
            stability_days=topic.estimated_stability_days,
            difficulty=topic.empirical_difficulty,
            review_count=topic.review_count,
            progress_layer=derived.progress_layer,
            delayed_recall_check=effective_recall,
            days_since_last_touch=derived.days_since_last_touch,
        )
        topic.estimated_stability_days = new_memory.stability_days
        topic.empirical_difficulty = new_memory.difficulty
        topic.review_count += 1
        topic.mastery_xp += derived.mastery_xp_earned
        topic.mastery_tier = determine_mastery_tier(
            stability_days=topic.estimated_stability_days,
            review_count=topic.review_count,
            mastery_xp=topic.mastery_xp,
        ).value

        previous_dt = _normalize_utc(topic.last_reviewed_at)
        if previous_dt is None or derived.session_dt > previous_dt:
            topic.last_reviewed_at = derived.session_dt

    db.commit()

    created = db.scalar(_session_query_with_relations().where(StudySession.id == session.id))
    assert created is not None
    return build_session_response(created)


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(session_id: int, db: Session = Depends(get_db)) -> SessionResponse:
    """Obtiene una sesión enriquecida con materia, tema y transferencias."""
    session = db.scalar(_session_query_with_relations().where(StudySession.id == session_id))
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la sesión con id={session_id}.",
        )
    return build_session_response(session)


@router.put("/{session_id}", response_model=SessionResponse)
def update_session(
    session_id: int,
    payload: SessionUpdate,
    db: Session = Depends(get_db),
) -> SessionResponse:
    """Edita una sesión existente y recalcula todos los valores derivados."""
    session = db.scalar(_session_query_with_relations().where(StudySession.id == session_id))
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la sesión con id={session_id}.",
        )

    fields_set = payload.model_fields_set
    new_subject_id = (
        payload.subject_id if "subject_id" in fields_set and payload.subject_id is not None else session.subject_id
    )
    new_topic_id = payload.topic_id if "topic_id" in fields_set else session.topic_id
    new_session_date = (
        payload.session_date
        if "session_date" in fields_set and payload.session_date is not None
        else session.session_date
    )
    new_start_time = (
        payload.start_time if "start_time" in fields_set and payload.start_time is not None else session.start_time
    )
    new_end_time = (
        payload.end_time if "end_time" in fields_set and payload.end_time is not None else session.end_time
    )
    new_timer_mode = (
        payload.timer_mode
        if "timer_mode" in fields_set and payload.timer_mode is not None
        else TimerMode(session.timer_mode)
    )
    new_interruptions = (
        payload.interruptions_count
        if "interruptions_count" in fields_set and payload.interruptions_count is not None
        else session.interruptions_count
    )
    new_post_energy = (
        payload.post_energy_level
        if "post_energy_level" in fields_set
        else session.post_energy_level
    )
    new_work_block = (
        payload.work_block_type
        if "work_block_type" in fields_set
        else (
            WorkBlockType(session.work_block_type)
            if session.work_block_type is not None
            else None
        )
    )
    new_recall = (
        payload.delayed_recall_check
        if "delayed_recall_check" in fields_set
        else (
            DelayedRecallCheck(session.delayed_recall_check)
            if session.delayed_recall_check is not None
            else None
        )
    )
    new_activities: list[SessionActivity] = (
        payload.activities
        if "activities" in fields_set and payload.activities is not None
        else [_parse_activity(a) for a in session.activities]
    )
    new_medium = (
        payload.medium
        if "medium" in fields_set
        else (StudyMedium(session.medium) if session.medium is not None else None)
    )
    new_ai_level = (
        payload.ai_delegation_level
        if "ai_delegation_level" in fields_set and payload.ai_delegation_level is not None
        else session.ai_delegation_level
    )
    new_effort = (
        payload.perceived_effort
        if "perceived_effort" in fields_set and payload.perceived_effort is not None
        else PerceivedEffort(session.perceived_effort)
    )

    subject, topic = _validate_subject_and_topic(
        db,
        new_subject_id,
        new_topic_id,
        require_topic_by_context=True,
    )
    tracking_mode = TrackingMode(subject.tracking_mode)
    validated_activities, validated_medium = _validate_mode_specific_inputs(
        tracking_mode,
        new_activities,
        new_medium,
    )
    effective_recall = new_recall if tracking_mode == TrackingMode.STUDY else None

    if "applied_topic_ids" in fields_set and payload.applied_topic_ids is not None:
        applied_topics = _resolve_applied_topics(db, payload.applied_topic_ids, new_topic_id)
        applied_count = len(applied_topics)
    else:
        existing_applied_ids = [link.topic_id for link in session.applied_topics]
        if new_topic_id is not None and new_topic_id in existing_applied_ids:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Un tema no puede enlazarse a sí mismo en applied_topic_ids.",
            )
        applied_topics = None
        applied_count = len(existing_applied_ids)

    derived = _compute_derived_metrics(
        db,
        subject_id=new_subject_id,
        tracking_mode=tracking_mode,
        topic=topic,
        session_date=new_session_date,
        start_time=new_start_time,
        end_time=new_end_time,
        timer_mode=new_timer_mode,
        interruptions_count=new_interruptions,
        work_block_type=new_work_block,
        post_energy_level=new_post_energy,
        delayed_recall_check=effective_recall,
        activities=validated_activities,
        medium=validated_medium,
        ai_delegation_level=new_ai_level,
        perceived_effort=new_effort,
        applied_topics_count=applied_count,
        exclude_session_id=session.id,
    )

    old_topic_id = session.topic_id
    old_mastery_xp = session.mastery_xp_earned

    session.subject_id = new_subject_id
    session.topic_id = new_topic_id
    session.session_date = new_session_date
    session.start_time = new_start_time
    session.end_time = new_end_time
    session.duration_minutes = derived.duration_minutes
    session.time_slot = derived.time_slot
    session.timer_mode = new_timer_mode.value
    if "breaks_taken" in fields_set and payload.breaks_taken is not None:
        session.breaks_taken = payload.breaks_taken
    session.interruptions_count = new_interruptions
    if "energy_level" in fields_set and payload.energy_level is not None:
        session.energy_level = payload.energy_level
    session.post_energy_level = new_post_energy
    session.work_block_type = (
        derived.work_block_type.value if derived.work_block_type is not None else None
    )
    session.delayed_recall_check = effective_recall.value if effective_recall is not None else None
    session.days_since_last_touch = derived.days_since_last_touch
    session.was_in_optimal_window = derived.was_in_optimal_window
    session.activities = [a.value for a in validated_activities]
    session.medium = validated_medium.value if validated_medium is not None else None
    session.ai_delegation_level = new_ai_level
    session.perceived_effort = new_effort.value
    session.daily_sequence_type = derived.daily_sequence_type.value
    session.same_topic_daily_block_index = derived.same_topic_daily_block_index
    session.progress_layer = derived.progress_layer.value
    session.avatar_xp_earned = derived.avatar_xp_earned
    session.mastery_xp_earned = derived.mastery_xp_earned
    if "notes" in fields_set:
        session.notes = payload.notes
    if "experimental_modules" in fields_set and payload.experimental_modules is not None:
        session.experimental_modules = dict(payload.experimental_modules)

    if applied_topics is not None:
        db.execute(
            delete(SessionAppliedTopic).where(SessionAppliedTopic.session_id == session.id)
        )
        for applied_topic in applied_topics:
            db.add(SessionAppliedTopic(session_id=session.id, topic_id=applied_topic.id))

    if "tags" in fields_set and payload.tags is not None:
        db.execute(delete(SessionTag).where(SessionTag.session_id == session.id))
        for tag_obj in _resolve_or_create_tags(db, payload.tags):
            db.add(SessionTag(session_id=session.id, tag_id=tag_obj.id))

    # Ajustar delta de mastery_xp solo cuando aplica (Estudio)
    if old_topic_id == new_topic_id and topic is not None:
        if tracking_mode == TrackingMode.STUDY or old_mastery_xp > 0:
            xp_delta = derived.mastery_xp_earned - old_mastery_xp
            topic.mastery_xp = max(0, topic.mastery_xp + xp_delta)
            topic.mastery_tier = determine_mastery_tier(
                stability_days=topic.estimated_stability_days,
                review_count=topic.review_count,
                mastery_xp=topic.mastery_xp,
            ).value
    else:
        if old_topic_id is not None and old_mastery_xp > 0:
            old_topic = db.get(Topic, old_topic_id)
            if old_topic is not None:
                old_topic.mastery_xp = max(0, old_topic.mastery_xp - old_mastery_xp)
                old_topic.mastery_tier = determine_mastery_tier(
                    stability_days=old_topic.estimated_stability_days,
                    review_count=old_topic.review_count,
                    mastery_xp=old_topic.mastery_xp,
                ).value
        if tracking_mode == TrackingMode.STUDY and topic is not None:
            topic.mastery_xp += derived.mastery_xp_earned
            topic.mastery_tier = determine_mastery_tier(
                stability_days=topic.estimated_stability_days,
                review_count=topic.review_count,
                mastery_xp=topic.mastery_xp,
            ).value

    db.commit()

    updated = db.scalar(_session_query_with_relations().where(StudySession.id == session.id))
    assert updated is not None
    return build_session_response(updated)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, db: Session = Depends(get_db)) -> Response:
    """Elimina una sesión de estudio."""
    session = db.get(StudySession, session_id)
    if session is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la sesión con id={session_id}.",
        )

    db.delete(session)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
