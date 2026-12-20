"""Servicio de gestión de Sesiones (Estudio y Trabajo), preview, filtros y CSV."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
import csv
from dataclasses import dataclass
from datetime import date, datetime, time
import io
from typing import Any

from sqlalchemy import Select, delete, exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.domain import (
    ActivityType,
    AiDesignMode,
    DailySequenceType,
    DelayedRecallCheck,
    PauseEvent,
    PerceivedEffort,
    ProcessingModality,
    ProgressLayer,
    SessionContinuityMetrics,
    SessionTimingInput,
    StudyMedium,
    SubjectContext,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
    analyze_day_continuity,
    calculate_duration_minutes,
    calculate_focus_efficiency_pct,
    calculate_longest_focus_streak,
    calculate_session_xp,
    calculate_work_session_xp,
    classify_daily_sequence,
    classify_progress_layer,
    classify_work_progress_layer,
    determine_time_slot,
    evaluate_cognitive_debt,
    is_in_optimal_window,
    normalize_tag_slug,
    parse_pause_events,
    suggest_work_block_type,
)
from app.models import SessionAppliedTopic, SessionTag, StudySession, Subject, Tag, Topic
from app.schemas import (
    AppliedTopicBrief,
    LatestSessionNoteResponse,
    PauseEventSchema,
    SessionActivity,
    SessionCreate,
    SessionGamificationDeltaSchema,
    SessionPreviewRequest,
    SessionPreviewResponse,
    SessionResponse,
    SessionsSummaryResponse,
    SessionUpdate,
    TagBrief,
)
from app.services.exceptions import NotFoundError, UnprocessableError
from app.services.gamification_service import sync_gamification_for_dates
from app.services.recalculation import (
    compute_continuity_by_session_id,
    recalculate_affected_state,
    replay_topic_state_before,
    session_to_timing_input,
)
from app.time_utils import combine_session_datetime

CONTEXTS_REQUIRING_TOPIC = (SubjectContext.ESCUELA, SubjectContext.CERTIFICACION)
STUDY_ACTIVITY_VALUES = frozenset(a.value for a in ActivityType)
WORK_ACTIVITY_VALUES = frozenset(a.value for a in WorkActivityType)


@dataclass(frozen=True, slots=True)
class SessionFilters:
    """Filtros combinables y paginación opcional para consultas de sesiones."""

    subject_id: int | None = None
    topic_id: int | None = None
    context: SubjectContext | None = None
    tracking_mode: TrackingMode | None = None
    tag: str | None = None
    exclude_tag: str | None = None
    ai_delegation_level: int | None = None
    medium: StudyMedium | None = None
    progress_layer: ProgressLayer | None = None
    date_from: date | None = None
    date_to: date | None = None
    search: str | None = None
    limit: int | None = None
    offset: int = 0


@dataclass(frozen=True, slots=True)
class _DerivedPreviewMetrics:
    tracking_mode: TrackingMode
    work_block_type: WorkBlockType | None
    duration_minutes: int
    time_slot: str
    daily_sequence_type: DailySequenceType
    same_topic_daily_block_index: int
    progress_layer: ProgressLayer
    days_since_last_touch: float | None
    was_in_optimal_window: bool
    longest_focus_streak_minutes: int | None
    sustained_cycles_count: int
    has_flow_immersion: bool
    continuity_bonuses_awarded: int
    avatar_xp_earned: int
    mastery_xp_earned: int
    session_dt: datetime


def _resolve_study_cognitive_dimensions(
    tracking_mode: TrackingMode,
    ai_delegation_level: int,
    ai_design_mode: AiDesignMode | None,
    processing_modality: ProcessingModality | None,
) -> tuple[AiDesignMode | None, ProcessingModality | None]:
    """Aísla dimensiones cognitivas al modo Estudio y normaliza `sin_ia` cuando IA=0."""
    if tracking_mode != TrackingMode.STUDY:
        return None, None
    resolved_mode = ai_design_mode
    if ai_delegation_level == 0:
        resolved_mode = AiDesignMode.SIN_IA if (resolved_mode is not None or processing_modality is not None) else None
    return resolved_mode, processing_modality


def _shift_time_by_minutes(base_time: time, offset_minutes: int) -> time:
    total = (base_time.hour * 60 + base_time.minute + offset_minutes) % 1440
    return time(total // 60, total % 60)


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
            raise UnprocessableError(
                "Las actividades seleccionadas corresponden a modo Trabajo, no a Estudio."
            )
        if medium is None:
            raise UnprocessableError(
                "El campo medium es obligatorio para sesiones en modo Estudio."
            )
        return [ActivityType(val) for val in raw_values], medium

    if any(val not in WORK_ACTIVITY_VALUES for val in raw_values):
        raise UnprocessableError(
            "Las actividades seleccionadas corresponden a modo Estudio, no a Trabajo."
        )
    return [WorkActivityType(val) for val in raw_values], None


def _compute_single_session_fields(
    *,
    tracking_mode: TrackingMode,
    start_time: time,
    end_time: time,
    actual_end_time: time | None = None,
    interruptions_count: int,
    work_block_type: WorkBlockType | None,
    activities: list[SessionActivity],
    ai_delegation_level: int,
    pause_events: Sequence[PauseEvent | Mapping[str, Any]] | None = None,
    break_minutes: int | None = None,
    paused_minutes: int | None = None,
) -> tuple[int, str, WorkBlockType | None, ProgressLayer]:
    """Calcula duración, franja por punto medio real, tipo de bloque y capa de progreso."""
    try:
        duration_minutes = calculate_duration_minutes(start_time, end_time)
    except ValueError as exc:
        raise UnprocessableError(str(exc)) from exc

    time_slot = determine_time_slot(start_time, actual_end_time or end_time)
    if tracking_mode == TrackingMode.WORK:
        longest_streak = calculate_longest_focus_streak(duration_minutes, pause_events)
        resolved_block = work_block_type or suggest_work_block_type(
            interruptions_count=interruptions_count,
            duration_minutes=duration_minutes,
            longest_focus_streak=longest_streak,
            break_minutes=break_minutes,
            paused_minutes=paused_minutes,
        )
        progress_layer = classify_work_progress_layer(resolved_block)
        return duration_minutes, time_slot, resolved_block, progress_layer

    study_activities = [ActivityType(a.value) for a in activities]
    progress_layer = classify_progress_layer(study_activities, ai_delegation_level)
    return duration_minutes, time_slot, None, progress_layer


def _validate_subject_and_topic(
    db: Session,
    subject_id: int,
    topic_id: int | None,
    *,
    require_topic_by_context: bool = True,
) -> tuple[Subject, Topic | None]:
    subject = db.get(Subject, subject_id)
    if subject is None:
        raise NotFoundError(f"No existe la materia con id={subject_id}.")

    context = SubjectContext(subject.context)
    tracking_mode = TrackingMode(subject.tracking_mode)
    if (
        require_topic_by_context
        and tracking_mode == TrackingMode.STUDY
        and context in CONTEXTS_REQUIRING_TOPIC
        and topic_id is None
    ):
        raise UnprocessableError(
            f"El campo topic_id es obligatorio para materias con contexto '{context.value}'."
        )

    topic: Topic | None = None
    if topic_id is not None:
        topic = db.get(Topic, topic_id)
        if topic is None:
            raise NotFoundError(f"No existe el tema con id={topic_id}.")
        if topic.subject_id != subject_id:
            raise UnprocessableError(
                "El tema seleccionado no pertenece a la materia indicada."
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
        raise UnprocessableError("Un tema no puede enlazarse a sí mismo en applied_topic_ids.")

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
        raise NotFoundError(f"No existen los temas aplicados con id={missing}.")
    return [found_by_id[tid] for tid in applied_topic_ids]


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


def _session_query_with_relations() -> Select[tuple[StudySession]]:
    return select(StudySession).options(
        selectinload(StudySession.subject),
        selectinload(StudySession.topic),
        selectinload(StudySession.applied_topics)
        .selectinload(SessionAppliedTopic.topic)
        .selectinload(Topic.subject),
        selectinload(StudySession.session_tags).selectinload(SessionTag.tag),
    )


def _apply_session_filters(
    stmt: Select[tuple[StudySession]],
    filters: SessionFilters,
    *,
    apply_pagination: bool = True,
) -> Select[tuple[StudySession]]:
    joined_subject = False
    joined_topic = False

    if filters.subject_id is not None:
        stmt = stmt.where(StudySession.subject_id == filters.subject_id)
    if filters.topic_id is not None:
        stmt = stmt.where(StudySession.topic_id == filters.topic_id)
    if filters.context is not None:
        stmt = stmt.join(Subject, StudySession.subject_id == Subject.id)
        joined_subject = True
        stmt = stmt.where(Subject.context == filters.context.value)
    if filters.tracking_mode is not None:
        if not joined_subject:
            stmt = stmt.join(Subject, StudySession.subject_id == Subject.id)
            joined_subject = True
        stmt = stmt.where(Subject.tracking_mode == filters.tracking_mode.value)
    if filters.tag is not None and filters.tag.strip():
        try:
            tag_slug = normalize_tag_slug(filters.tag)
        except ValueError:
            tag_slug = ""
        stmt = (
            stmt.join(SessionTag, SessionTag.session_id == StudySession.id)
            .join(Tag, SessionTag.tag_id == Tag.id)
            .where(Tag.slug == tag_slug)
        )
    if filters.exclude_tag is not None and filters.exclude_tag.strip():
        try:
            exclude_slug = normalize_tag_slug(filters.exclude_tag)
        except ValueError:
            exclude_slug = ""
        if exclude_slug:
            excluded_tag_exists = exists(
                select(1)
                .select_from(SessionTag)
                .join(Tag, SessionTag.tag_id == Tag.id)
                .where(
                    SessionTag.session_id == StudySession.id,
                    Tag.slug == exclude_slug,
                )
            )
            stmt = stmt.where(~excluded_tag_exists)
    if filters.ai_delegation_level is not None:
        stmt = stmt.where(StudySession.ai_delegation_level == filters.ai_delegation_level)
    if filters.medium is not None:
        stmt = stmt.where(StudySession.medium == filters.medium.value)
    if filters.progress_layer is not None:
        stmt = stmt.where(StudySession.progress_layer == filters.progress_layer.value)
    if filters.date_from is not None:
        stmt = stmt.where(StudySession.session_date >= filters.date_from)
    if filters.date_to is not None:
        stmt = stmt.where(StudySession.session_date <= filters.date_to)
    if filters.search is not None and filters.search.strip():
        pattern = f"%{filters.search.strip()}%"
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

    stmt = stmt.order_by(
        StudySession.session_date.desc(),
        StudySession.start_time.desc(),
        StudySession.id.desc(),
    )

    if apply_pagination:
        if filters.offset > 0:
            stmt = stmt.offset(filters.offset)
        if filters.limit is not None:
            stmt = stmt.limit(filters.limit)

    return stmt


def _load_continuity_for_sessions(
    db: Session,
    sessions: Sequence[StudySession],
) -> dict[int, SessionContinuityMetrics]:
    """Calcula métricas de continuidad usando todas las sesiones de las fechas involucradas."""
    dates = {s.session_date for s in sessions}
    if not dates:
        return {}
    stmt = (
        select(StudySession)
        .options(selectinload(StudySession.subject))
        .where(StudySession.session_date.in_(dates))
        .order_by(
            StudySession.session_date.asc(),
            StudySession.start_time.asc(),
            StudySession.id.asc(),
        )
    )
    all_day_sessions = list(db.scalars(stmt).all())
    return compute_continuity_by_session_id(all_day_sessions)


def build_session_response(
    session: StudySession,
    *,
    continuity: SessionContinuityMetrics | None = None,
    gamification_delta: SessionGamificationDeltaSchema | None = None,
) -> SessionResponse:
    """Construye la respuesta enriquecida de una sesión con materia, tema y transferencias."""
    resolved_continuity = (
        continuity
        if continuity is not None
        else analyze_day_continuity([session_to_timing_input(session)])[session.id]
    )
    pause_events_out = (
        [PauseEventSchema.model_validate(ev) for ev in session.pause_events]
        if session.pause_events is not None
        else None
    )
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
    tracking_mode_val = (
        TrackingMode(session.subject.tracking_mode)
        if session.subject is not None
        else TrackingMode.STUDY
    )
    debt = evaluate_cognitive_debt(
        processing_modality=session.processing_modality,
        ai_design_mode=session.ai_design_mode,
        ai_delegation_level=session.ai_delegation_level,
        tracking_mode=tracking_mode_val,
    )

    focus_efficiency_pct = calculate_focus_efficiency_pct(
        duration_minutes=session.duration_minutes,
        break_minutes=session.break_minutes,
        paused_minutes=session.paused_minutes,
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
        actual_end_time=session.actual_end_time,
        duration_minutes=session.duration_minutes,
        time_slot=session.time_slot,
        timer_mode=TimerMode(session.timer_mode),
        breaks_taken=session.breaks_taken,
        break_minutes=session.break_minutes,
        paused_minutes=session.paused_minutes,
        pause_events=pause_events_out,
        focus_efficiency_pct=focus_efficiency_pct,
        longest_focus_streak_minutes=resolved_continuity.longest_focus_streak_minutes,
        sustained_cycles_count=resolved_continuity.sustained_cycles_count,
        inter_session_cycle=resolved_continuity.inter_session_cycle,
        has_flow_immersion=resolved_continuity.has_flow_immersion,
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
        ai_design_mode=(
            AiDesignMode(session.ai_design_mode) if session.ai_design_mode is not None else None
        ),
        processing_modality=(
            ProcessingModality(session.processing_modality)
            if session.processing_modality is not None
            else None
        ),
        cognitive_debt_score=debt.score if debt is not None else None,
        cognitive_debt_risk=debt.risk if debt is not None else None,
        intention_processing_gap=debt.intention_processing_gap if debt is not None else False,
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
        gamification_delta=gamification_delta,
        created_at=session.created_at,
    )


def list_sessions(db: Session, filters: SessionFilters) -> list[SessionResponse]:
    """Lista sesiones ordenadas descendentemente con filtros y paginación opcional."""
    stmt = _apply_session_filters(_session_query_with_relations(), filters, apply_pagination=True)
    sessions = list(db.scalars(stmt).all())
    continuity_map = _load_continuity_for_sessions(db, sessions)
    return [
        build_session_response(item, continuity=continuity_map.get(item.id)) for item in sessions
    ]


def get_latest_session_note(
    db: Session,
    *,
    subject_id: int,
    topic_id: int | None = None,
) -> LatestSessionNoteResponse:
    """Devuelve la última nota no vacía del tema seleccionado o del espacio si no hay tema."""
    stmt = (
        select(StudySession)
        .options(selectinload(StudySession.topic))
        .where(
            StudySession.subject_id == subject_id,
            StudySession.notes.is_not(None),
            func.btrim(StudySession.notes) != "",
        )
    )
    if topic_id is not None:
        stmt = stmt.where(StudySession.topic_id == topic_id)

    stmt = stmt.order_by(
        StudySession.session_date.desc(),
        StudySession.start_time.desc(),
        StudySession.id.desc(),
    ).limit(1)

    latest = db.scalar(stmt)
    if latest is None or latest.notes is None:
        return LatestSessionNoteResponse(has_note=False)

    return LatestSessionNoteResponse(
        has_note=True,
        session_id=latest.id,
        session_date=latest.session_date,
        subject_id=latest.subject_id,
        topic_id=latest.topic_id,
        topic_name=latest.topic.name if latest.topic is not None else None,
        notes=latest.notes.strip(),
    )


def get_sessions_summary(db: Session, filters: SessionFilters) -> SessionsSummaryResponse:
    """Calcula la tira resumen filtrable para la pestaña Sesiones (100 % backend)."""
    stmt = _apply_session_filters(_session_query_with_relations(), filters, apply_pagination=False)
    sessions = list(db.scalars(stmt).all())
    if not sessions:
        return SessionsSummaryResponse()

    continuity_map = _load_continuity_for_sessions(db, sessions)
    total_sessions = len(sessions)
    total_net_minutes = sum(s.duration_minutes for s in sessions)
    sustained_cycles_total = sum(
        continuity_map[s.id].sustained_cycles_count for s in sessions if s.id in continuity_map
    )
    streaks = [
        streak
        for s in sessions
        if s.id in continuity_map
        and (streak := continuity_map[s.id].longest_focus_streak_minutes) is not None
    ]
    efficiencies = [
        eff
        for s in sessions
        if (
            eff := calculate_focus_efficiency_pct(
                duration_minutes=s.duration_minutes,
                break_minutes=s.break_minutes,
                paused_minutes=s.paused_minutes,
            )
        )
        is not None
    ]

    return SessionsSummaryResponse(
        total_sessions=total_sessions,
        total_net_minutes=total_net_minutes,
        sustained_cycles_total=sustained_cycles_total,
        avg_duration_minutes=round(total_net_minutes / total_sessions, 1),
        avg_longest_focus_streak_minutes=(
            round(sum(streaks) / len(streaks), 1) if streaks else None
        ),
        longest_focus_streak_sample_count=len(streaks),
        avg_focus_efficiency_pct=(
            round(sum(efficiencies) / len(efficiencies), 1) if efficiencies else None
        ),
        focus_efficiency_sample_count=len(efficiencies),
    )


def export_sessions_csv(db: Session, filters: SessionFilters) -> bytes:
    """Exporta sesiones filtradas en CSV UTF-8 con BOM compatible con Excel."""
    stmt = _apply_session_filters(_session_query_with_relations(), filters, apply_pagination=False)
    sessions = list(db.scalars(stmt).all())
    continuity_map = _load_continuity_for_sessions(db, sessions)

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "id",
            "fecha",
            "hora_inicio",
            "hora_fin",
            "hora_fin_real",
            "duracion_min",
            "franja",
            "modo_seguimiento",
            "contexto",
            "materia_proyecto",
            "tema_hito",
            "modo_temporizador",
            "tipo_bloque_trabajo",
            "descansos",
            "min_descanso",
            "min_pausa",
            "ratio_foco_pct",
            "tramo_continuo_max_min",
            "bloques_encadenados",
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
            "modo_diseno_ia",
            "modalidad_procesamiento",
            "deuda_cognitiva_score",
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
        debt = evaluate_cognitive_debt(
            processing_modality=s.processing_modality,
            ai_design_mode=s.ai_design_mode,
            ai_delegation_level=s.ai_delegation_level,
            tracking_mode=(
                s.subject.tracking_mode if s.subject is not None else TrackingMode.STUDY.value
            ),
        )
        focus_efficiency_pct = calculate_focus_efficiency_pct(
            duration_minutes=s.duration_minutes,
            break_minutes=s.break_minutes,
            paused_minutes=s.paused_minutes,
        )
        cont = continuity_map.get(s.id)
        longest_streak = cont.longest_focus_streak_minutes if cont is not None else None
        sustained_cycles = cont.sustained_cycles_count if cont is not None else 0
        writer.writerow(
            [
                s.id,
                s.session_date.isoformat(),
                s.start_time.strftime("%H:%M"),
                s.end_time.strftime("%H:%M"),
                s.actual_end_time.strftime("%H:%M") if s.actual_end_time is not None else "",
                s.duration_minutes,
                s.time_slot,
                s.subject.tracking_mode if s.subject is not None else "study",
                s.subject.context if s.subject is not None else "",
                s.subject.name if s.subject is not None else "",
                s.topic.name if s.topic is not None else "",
                s.timer_mode,
                s.work_block_type or "",
                s.breaks_taken,
                s.break_minutes if s.break_minutes is not None else "",
                s.paused_minutes if s.paused_minutes is not None else "",
                focus_efficiency_pct if focus_efficiency_pct is not None else "",
                longest_streak if longest_streak is not None else "",
                sustained_cycles,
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
                s.ai_design_mode or "",
                s.processing_modality or "",
                debt.score if debt is not None else "",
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

    return buffer.getvalue().encode("utf-8-sig")


def _compute_preview_metrics(
    db: Session,
    *,
    subject_id: int,
    tracking_mode: TrackingMode,
    topic: Topic | None,
    session_date: date,
    start_time: time,
    end_time: time,
    actual_end_time: time | None = None,
    timer_mode: TimerMode,
    break_minutes: int | None = None,
    paused_minutes: int | None = None,
    pause_events: list[PauseEventSchema] | None = None,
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
) -> _DerivedPreviewMetrics:
    parsed_pause_events = (
        parse_pause_events([ev.model_dump(mode="json") for ev in pause_events])
        if pause_events is not None
        else None
    )
    duration_minutes, time_slot, resolved_block, progress_layer = _compute_single_session_fields(
        tracking_mode=tracking_mode,
        start_time=start_time,
        end_time=end_time,
        actual_end_time=actual_end_time,
        interruptions_count=interruptions_count,
        work_block_type=work_block_type,
        activities=activities,
        ai_delegation_level=ai_delegation_level,
        pause_events=parsed_pause_events,
        break_minutes=break_minutes,
        paused_minutes=paused_minutes,
    )
    session_dt = combine_session_datetime(session_date, start_time)

    day_stmt = (
        select(StudySession)
        .options(selectinload(StudySession.subject))
        .where(
            StudySession.session_date == session_date,
            StudySession.start_time <= start_time,
        )
        .order_by(StudySession.start_time.asc(), StudySession.id.asc())
    )
    if exclude_session_id is not None:
        day_stmt = day_stmt.where(StudySession.id != exclude_session_id)
    day_sessions = list(db.scalars(day_stmt).all())

    candidate_id = max((s.id for s in day_sessions), default=0) + 1
    timing_inputs = [session_to_timing_input(s) for s in day_sessions]
    timing_inputs.append(
        SessionTimingInput(
            session_id=candidate_id,
            start_time=start_time,
            end_time=end_time,
            actual_end_time=actual_end_time,
            duration_minutes=duration_minutes,
            timer_mode=timer_mode,
            pause_events=parsed_pause_events,
            tracking_mode=tracking_mode,
            work_block_type=resolved_block,
        )
    )
    continuity_by_id = analyze_day_continuity(timing_inputs)
    candidate_continuity = continuity_by_id[candidate_id]
    prior_continuity_bonuses = sum(
        continuity_by_id[s.id].continuity_bonuses_awarded for s in day_sessions
    )

    day_entries = [(s.subject_id, s.topic_id) for s in day_sessions]
    topic_id = topic.id if topic is not None else None
    daily_sequence_type = classify_daily_sequence(day_entries, subject_id, topic_id)

    same_topic_count = (
        sum(1 for s in day_sessions if s.topic_id == topic_id) if topic_id is not None else 0
    )
    same_topic_daily_block_index = same_topic_count + 1
    prior_daily_minutes = sum(s.duration_minutes for s in day_sessions)

    if tracking_mode == TrackingMode.WORK:
        assert resolved_block is not None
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
            continuity_bonuses_count=candidate_continuity.raw_continuity_bonuses,
            prior_daily_continuity_bonuses=prior_continuity_bonuses,
        )
        return _DerivedPreviewMetrics(
            tracking_mode=tracking_mode,
            work_block_type=resolved_block,
            duration_minutes=duration_minutes,
            time_slot=time_slot,
            daily_sequence_type=daily_sequence_type,
            same_topic_daily_block_index=same_topic_daily_block_index,
            progress_layer=progress_layer,
            days_since_last_touch=None,
            was_in_optimal_window=False,
            longest_focus_streak_minutes=candidate_continuity.longest_focus_streak_minutes,
            sustained_cycles_count=candidate_continuity.sustained_cycles_count,
            has_flow_immersion=candidate_continuity.has_flow_immersion,
            continuity_bonuses_awarded=candidate_continuity.continuity_bonuses_awarded,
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

    days_since_last_touch: float | None = None
    was_in_optimal = False
    if topic is not None:
        prior_stability, _, prior_last_reviewed = replay_topic_state_before(
            db,
            topic,
            session_date=session_date,
            start_time=start_time,
            exclude_session_id=exclude_session_id,
        )
        if prior_last_reviewed is not None:
            delta_days = max(
                0.0, round((session_dt - prior_last_reviewed).total_seconds() / 86400.0, 2)
            )
            days_since_last_touch = delta_days
            was_in_optimal = is_in_optimal_window(
                days_since_last_touch=delta_days,
                stability_days=prior_stability,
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
        continuity_bonuses_count=candidate_continuity.raw_continuity_bonuses,
        prior_daily_continuity_bonuses=prior_continuity_bonuses,
        has_flow_immersion=candidate_continuity.has_flow_immersion,
    )

    return _DerivedPreviewMetrics(
        tracking_mode=tracking_mode,
        work_block_type=None,
        duration_minutes=duration_minutes,
        time_slot=time_slot,
        daily_sequence_type=daily_sequence_type,
        same_topic_daily_block_index=same_topic_daily_block_index,
        progress_layer=progress_layer,
        days_since_last_touch=days_since_last_touch,
        was_in_optimal_window=was_in_optimal,
        longest_focus_streak_minutes=candidate_continuity.longest_focus_streak_minutes,
        sustained_cycles_count=candidate_continuity.sustained_cycles_count,
        has_flow_immersion=candidate_continuity.has_flow_immersion,
        continuity_bonuses_awarded=candidate_continuity.continuity_bonuses_awarded,
        avatar_xp_earned=xp_result.avatar_xp_earned,
        mastery_xp_earned=xp_result.mastery_xp_earned,
        session_dt=session_dt,
    )


def preview_session(db: Session, payload: SessionPreviewRequest) -> SessionPreviewResponse:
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

    derived = _compute_preview_metrics(
        db,
        subject_id=payload.subject_id,
        tracking_mode=tracking_mode,
        topic=topic,
        session_date=payload.session_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        actual_end_time=payload.actual_end_time,
        timer_mode=payload.timer_mode,
        break_minutes=payload.break_minutes,
        paused_minutes=payload.paused_minutes,
        pause_events=payload.pause_events,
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
        longest_focus_streak_minutes=derived.longest_focus_streak_minutes,
        sustained_cycles_count=derived.sustained_cycles_count,
        has_flow_immersion=derived.has_flow_immersion,
        continuity_bonuses_awarded=derived.continuity_bonuses_awarded,
        avatar_xp_earned=derived.avatar_xp_earned,
        mastery_xp_earned=derived.mastery_xp_earned,
    )


def create_session_record(
    db: Session,
    payload: SessionCreate,
    *,
    commit: bool = True,
    recalculate: bool = True,
) -> tuple[StudySession, set[int]]:
    """Persiste una sesión validada con sus etiquetas y transferencias.

    Permite inserción por lotes (seed o importación CSV) pasando
    `commit=False, recalculate=False` y llamando luego a `recalculate_affected_state`.
    Devuelve `(session, affected_topic_ids)`.
    """
    subject, _topic = _validate_subject_and_topic(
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
    resolved_ai_design_mode, resolved_processing_modality = _resolve_study_cognitive_dimensions(
        tracking_mode,
        payload.ai_delegation_level,
        payload.ai_design_mode,
        payload.processing_modality,
    )

    raw_pause_events = (
        [ev.model_dump(mode="json") for ev in payload.pause_events]
        if payload.pause_events is not None
        else None
    )
    duration_minutes, time_slot, resolved_block, progress_layer = _compute_single_session_fields(
        tracking_mode=tracking_mode,
        start_time=payload.start_time,
        end_time=payload.end_time,
        actual_end_time=payload.actual_end_time,
        interruptions_count=payload.interruptions_count,
        work_block_type=payload.work_block_type,
        activities=validated_activities,
        ai_delegation_level=payload.ai_delegation_level,
        pause_events=raw_pause_events,
        break_minutes=payload.break_minutes,
        paused_minutes=payload.paused_minutes,
    )

    session = StudySession(
        subject_id=payload.subject_id,
        topic_id=payload.topic_id,
        session_date=payload.session_date,
        start_time=payload.start_time,
        end_time=payload.end_time,
        actual_end_time=payload.actual_end_time,
        duration_minutes=duration_minutes,
        time_slot=time_slot,
        timer_mode=payload.timer_mode.value,
        breaks_taken=payload.breaks_taken,
        break_minutes=payload.break_minutes,
        paused_minutes=payload.paused_minutes,
        pause_events=raw_pause_events,
        interruptions_count=payload.interruptions_count,
        energy_level=payload.energy_level,
        post_energy_level=payload.post_energy_level,
        work_block_type=resolved_block.value if resolved_block is not None else None,
        delayed_recall_check=(
            effective_recall.value if effective_recall is not None else None
        ),
        days_since_last_touch=None,
        was_in_optimal_window=False,
        activities=[a.value for a in validated_activities],
        medium=validated_medium.value if validated_medium is not None else None,
        ai_delegation_level=payload.ai_delegation_level,
        ai_design_mode=(
            resolved_ai_design_mode.value if resolved_ai_design_mode is not None else None
        ),
        processing_modality=(
            resolved_processing_modality.value
            if resolved_processing_modality is not None
            else None
        ),
        perceived_effort=payload.perceived_effort.value,
        daily_sequence_type=DailySequenceType.BLOCKED.value,
        same_topic_daily_block_index=1,
        progress_layer=progress_layer.value,
        avatar_xp_earned=0,
        mastery_xp_earned=0,
        notes=payload.notes,
        experimental_modules=dict(payload.experimental_modules),
    )
    db.add(session)
    db.flush()

    for tag_obj in _resolve_or_create_tags(db, payload.tags):
        db.add(SessionTag(session_id=session.id, tag_id=tag_obj.id))

    for applied_topic in applied_topics:
        db.add(SessionAppliedTopic(session_id=session.id, topic_id=applied_topic.id))

    affected_topic_ids = {
        tid
        for tid in [payload.topic_id, *(t.id for t in applied_topics)]
        if tid is not None
    }
    if recalculate:
        recalculate_affected_state(
            db,
            affected_dates={payload.session_date},
            affected_topic_ids=affected_topic_ids,
        )
    if commit:
        db.commit()

    return session, affected_topic_ids


def create_session(db: Session, payload: SessionCreate) -> SessionResponse:
    """Registra una sesión en transacción ACID con recálculo cronológico y gamificación."""
    session, _ = create_session_record(db, payload, commit=False, recalculate=True)
    gamification_delta = sync_gamification_for_dates(
        db,
        affected_dates={payload.session_date},
        commit=False,
    )
    db.commit()
    created = db.scalar(
        _session_query_with_relations()
        .where(StudySession.id == session.id)
        .execution_options(populate_existing=True)
    )
    assert created is not None
    continuity_map = _load_continuity_for_sessions(db, [created])
    return build_session_response(
        created,
        continuity=continuity_map.get(created.id),
        gamification_delta=gamification_delta,
    )


def get_session(db: Session, session_id: int) -> SessionResponse:
    """Obtiene una sesión enriquecida con materia, tema y transferencias."""
    session = db.scalar(_session_query_with_relations().where(StudySession.id == session_id))
    if session is None:
        raise NotFoundError(f"No existe la sesión con id={session_id}.")
    continuity_map = _load_continuity_for_sessions(db, [session])
    return build_session_response(session, continuity=continuity_map.get(session.id))


def update_session(db: Session, session_id: int, payload: SessionUpdate) -> SessionResponse:
    """Edita una sesión existente y recalcula de forma consistente días y temas afectados."""
    session = db.scalar(_session_query_with_relations().where(StudySession.id == session_id))
    if session is None:
        raise NotFoundError(f"No existe la sesión con id={session_id}.")

    fields_set = payload.model_fields_set
    new_subject_id = (
        payload.subject_id
        if "subject_id" in fields_set and payload.subject_id is not None
        else session.subject_id
    )
    new_topic_id = payload.topic_id if "topic_id" in fields_set else session.topic_id
    new_session_date = (
        payload.session_date
        if "session_date" in fields_set and payload.session_date is not None
        else session.session_date
    )
    new_start_time = (
        payload.start_time
        if "start_time" in fields_set and payload.start_time is not None
        else session.start_time
    )
    new_end_time = (
        payload.end_time
        if "end_time" in fields_set and payload.end_time is not None
        else session.end_time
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
    new_ai_design_mode = (
        payload.ai_design_mode
        if "ai_design_mode" in fields_set
        else (
            AiDesignMode(session.ai_design_mode)
            if session.ai_design_mode is not None
            else None
        )
    )
    new_processing_modality = (
        payload.processing_modality
        if "processing_modality" in fields_set
        else (
            ProcessingModality(session.processing_modality)
            if session.processing_modality is not None
            else None
        )
    )
    new_effort = (
        payload.perceived_effort
        if "perceived_effort" in fields_set and payload.perceived_effort is not None
        else PerceivedEffort(session.perceived_effort)
    )

    subject, _topic = _validate_subject_and_topic(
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
    resolved_ai_design_mode, resolved_processing_modality = _resolve_study_cognitive_dimensions(
        tracking_mode,
        new_ai_level,
        new_ai_design_mode,
        new_processing_modality,
    )

    old_date = session.session_date
    old_topic_id = session.topic_id
    old_applied_ids = {link.topic_id for link in session.applied_topics}

    if "applied_topic_ids" in fields_set and payload.applied_topic_ids is not None:
        applied_topics = _resolve_applied_topics(db, payload.applied_topic_ids, new_topic_id)
        new_applied_ids = {t.id for t in applied_topics}
    else:
        if new_topic_id is not None and new_topic_id in old_applied_ids:
            raise UnprocessableError(
                "Un tema no puede enlazarse a sí mismo en applied_topic_ids."
            )
        applied_topics = None
        new_applied_ids = set(old_applied_ids)

    new_break_minutes = (
        payload.break_minutes if "break_minutes" in fields_set else session.break_minutes
    )
    new_paused_minutes = (
        payload.paused_minutes if "paused_minutes" in fields_set else session.paused_minutes
    )
    if "pause_events" in fields_set:
        new_pause_events: list[dict[str, Any]] | None = (
            [ev.model_dump(mode="json") for ev in payload.pause_events]
            if payload.pause_events is not None
            else None
        )
    else:
        new_pause_events = session.pause_events

    try:
        candidate_duration = calculate_duration_minutes(new_start_time, new_end_time)
    except ValueError as exc:
        raise UnprocessableError(str(exc)) from exc

    timing_changed = (
        new_start_time != session.start_time
        or new_end_time != session.end_time
        or new_break_minutes != session.break_minutes
        or new_paused_minutes != session.paused_minutes
    )
    if "actual_end_time" in fields_set:
        new_actual_end_time = payload.actual_end_time
    elif session.actual_end_time is not None and timing_changed:
        new_actual_end_time = _shift_time_by_minutes(
            new_start_time,
            candidate_duration + (new_break_minutes or 0) + (new_paused_minutes or 0),
        )
    else:
        new_actual_end_time = session.actual_end_time

    duration_minutes, time_slot, resolved_block, progress_layer = _compute_single_session_fields(
        tracking_mode=tracking_mode,
        start_time=new_start_time,
        end_time=new_end_time,
        actual_end_time=new_actual_end_time,
        interruptions_count=new_interruptions,
        work_block_type=new_work_block,
        activities=validated_activities,
        ai_delegation_level=new_ai_level,
        pause_events=new_pause_events,
        break_minutes=new_break_minutes,
        paused_minutes=new_paused_minutes,
    )

    session.subject_id = new_subject_id
    session.topic_id = new_topic_id
    session.session_date = new_session_date
    session.start_time = new_start_time
    session.end_time = new_end_time
    session.actual_end_time = new_actual_end_time
    session.duration_minutes = duration_minutes
    session.time_slot = time_slot
    session.timer_mode = new_timer_mode.value
    if "breaks_taken" in fields_set and payload.breaks_taken is not None:
        session.breaks_taken = payload.breaks_taken
    session.break_minutes = new_break_minutes
    session.paused_minutes = new_paused_minutes
    session.pause_events = new_pause_events
    session.interruptions_count = new_interruptions
    if "energy_level" in fields_set and payload.energy_level is not None:
        session.energy_level = payload.energy_level
    session.post_energy_level = new_post_energy
    session.work_block_type = resolved_block.value if resolved_block is not None else None
    session.delayed_recall_check = effective_recall.value if effective_recall is not None else None
    session.activities = [a.value for a in validated_activities]
    session.medium = validated_medium.value if validated_medium is not None else None
    session.ai_delegation_level = new_ai_level
    session.ai_design_mode = (
        resolved_ai_design_mode.value if resolved_ai_design_mode is not None else None
    )
    session.processing_modality = (
        resolved_processing_modality.value
        if resolved_processing_modality is not None
        else None
    )
    session.perceived_effort = new_effort.value
    session.progress_layer = progress_layer.value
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

    affected_topic_ids = {
        tid
        for tid in [old_topic_id, new_topic_id, *old_applied_ids, *new_applied_ids]
        if tid is not None
    }
    recalculate_affected_state(
        db,
        affected_dates={old_date, new_session_date},
        affected_topic_ids=affected_topic_ids,
    )
    gamification_delta = sync_gamification_for_dates(
        db,
        affected_dates={old_date, new_session_date},
        commit=False,
    )
    db.commit()

    updated = db.scalar(
        _session_query_with_relations()
        .where(StudySession.id == session.id)
        .execution_options(populate_existing=True)
    )
    assert updated is not None
    continuity_map = _load_continuity_for_sessions(db, [updated])
    return build_session_response(
        updated,
        continuity=continuity_map.get(updated.id),
        gamification_delta=gamification_delta,
    )


def delete_session(db: Session, session_id: int) -> None:
    """Elimina una sesión y recalcula de forma consistente el día y estado DSR/XP afectado."""
    session = db.scalar(
        select(StudySession)
        .options(selectinload(StudySession.applied_topics))
        .where(StudySession.id == session_id)
    )
    if session is None:
        raise NotFoundError(f"No existe la sesión con id={session_id}.")

    affected_dates = {session.session_date}
    affected_topic_ids = {
        tid
        for tid in [session.topic_id, *(link.topic_id for link in session.applied_topics)]
        if tid is not None
    }

    db.delete(session)
    db.flush()
    recalculate_affected_state(
        db,
        affected_dates=affected_dates,
        affected_topic_ids=affected_topic_ids,
    )
    sync_gamification_for_dates(
        db,
        affected_dates=affected_dates,
        commit=False,
    )
    db.commit()
