"""Servicio determinista de recálculo cronológico de sesiones, días y estado DSR (DT-01).

Garantiza consistencia total al crear sesiones pasadas, editar cualquier campo
(fecha, tema, actividades, transferencias) o eliminar sesiones:
- Reconstruye `daily_sequence_type`, `same_topic_daily_block_index` y tope diario
  de Avatar XP en orden cronológico `(session_date, start_time, id)`.
- Reconstruye para cada tema afectado en modo Estudio su historial DSR completo
  (`estimated_stability_days`, `empirical_difficulty`, `review_count`,
  `mastery_xp`, `mastery_tier`, `last_reviewed_at`), incluyendo eventos de
  Transferencia Aplicada (`session_applied_topics`).
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.domain import (
    DEFAULT_DIFFICULTY,
    TRANSFER_MASTERY_XP_BONUS,
    ActivityType,
    DailySequenceType,
    DelayedRecallCheck,
    MasteryTier,
    PerceivedEffort,
    ProgressLayer,
    SessionContinuityMetrics,
    SessionTimingInput,
    StudyMedium,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
    analyze_day_continuity,
    apply_transfer_boost,
    calculate_session_xp,
    calculate_work_session_xp,
    classify_daily_sequence,
    determine_mastery_tier,
    is_in_optimal_window,
    parse_pause_events,
    suggest_work_block_type,
    update_topic_memory_state,
)
from app.models import SessionAppliedTopic, StudySession, Topic
from app.time_utils import combine_session_datetime

DEFAULT_INITIAL_STABILITY_DAYS: float = 2.0


def session_to_timing_input(sess: StudySession) -> SessionTimingInput:
    """Convierte una sesión ORM en entrada pura e inmutable para `analyze_day_continuity`."""
    tracking_mode = (
        TrackingMode(sess.subject.tracking_mode)
        if sess.subject is not None
        else TrackingMode.STUDY
    )
    work_block = (
        WorkBlockType(sess.work_block_type) if sess.work_block_type is not None else None
    )
    return SessionTimingInput(
        session_id=sess.id,
        start_time=sess.start_time,
        end_time=sess.end_time,
        actual_end_time=sess.actual_end_time,
        duration_minutes=sess.duration_minutes,
        timer_mode=TimerMode(sess.timer_mode),
        pause_events=parse_pause_events(sess.pause_events),
        tracking_mode=tracking_mode,
        work_block_type=work_block,
    )


def compute_continuity_by_session_id(
    sessions: Sequence[StudySession],
) -> dict[int, SessionContinuityMetrics]:
    """Agrupa sesiones por fecha y calcula continuidad intra/inter-sesión determinista."""
    by_day: dict[date, list[SessionTimingInput]] = defaultdict(list)
    for sess in sessions:
        by_day[sess.session_date].append(session_to_timing_input(sess))

    continuity: dict[int, SessionContinuityMetrics] = {}
    for day in sorted(by_day):
        continuity.update(analyze_day_continuity(by_day[day]))
    return continuity


@dataclass(frozen=True, slots=True)
class DaySessionContext:
    """Contexto derivado de las sesiones previas en la misma fecha."""

    daily_sequence_type: DailySequenceType
    same_topic_daily_block_index: int
    prior_daily_minutes: int
    interleaved_bonus_already_awarded_today: bool
    prior_daily_continuity_bonuses: int
    continuity: SessionContinuityMetrics


def _load_sessions_for_dates(db: Session, dates: set[date]) -> list[StudySession]:
    if not dates:
        return []
    stmt = (
        select(StudySession)
        .options(
            selectinload(StudySession.subject),
            selectinload(StudySession.applied_topics),
        )
        .where(StudySession.session_date.in_(dates))
        .order_by(
            StudySession.session_date.asc(),
            StudySession.start_time.asc(),
            StudySession.id.asc(),
        )
        .execution_options(populate_existing=True)
    )
    return list(db.scalars(stmt).all())


def _compute_day_contexts_from_sessions(
    sessions: list[StudySession],
) -> dict[int, DaySessionContext]:
    by_day: dict[date, list[StudySession]] = defaultdict(list)
    for sess in sessions:
        by_day[sess.session_date].append(sess)

    contexts: dict[int, DaySessionContext] = {}
    for day in sorted(by_day):
        ordered = sorted(by_day[day], key=lambda s: (s.start_time, s.id))
        day_continuity = analyze_day_continuity([session_to_timing_input(s) for s in ordered])
        prior_entries: list[tuple[int, int | None]] = []
        prior_topic_counts: dict[int, int] = defaultdict(int)
        prior_minutes = 0
        prior_continuity_bonuses = 0
        interleaved_awarded = False

        for sess in ordered:
            seq = classify_daily_sequence(prior_entries, sess.subject_id, sess.topic_id)
            block_idx = (prior_topic_counts[sess.topic_id] + 1) if sess.topic_id is not None else 1
            sess_continuity = day_continuity[sess.id]
            contexts[sess.id] = DaySessionContext(
                daily_sequence_type=seq,
                same_topic_daily_block_index=block_idx,
                prior_daily_minutes=prior_minutes,
                interleaved_bonus_already_awarded_today=interleaved_awarded,
                prior_daily_continuity_bonuses=prior_continuity_bonuses,
                continuity=sess_continuity,
            )

            prior_entries.append((sess.subject_id, sess.topic_id))
            if sess.topic_id is not None:
                prior_topic_counts[sess.topic_id] += 1
            prior_minutes += sess.duration_minutes
            prior_continuity_bonuses += sess_continuity.continuity_bonuses_awarded
            if seq == DailySequenceType.INTERLEAVED_RELATED:
                interleaved_awarded = True

    return contexts


def _recompute_non_topic_session_xp(
    sess: StudySession,
    ctx: DaySessionContext,
) -> None:
    """Actualiza campos derivados de día y XP para sesiones sin tema de Estudio (Trabajo o tema NULL)."""
    tracking_mode = (
        TrackingMode(sess.subject.tracking_mode) if sess.subject is not None else TrackingMode.STUDY
    )
    sess.daily_sequence_type = ctx.daily_sequence_type.value
    sess.same_topic_daily_block_index = ctx.same_topic_daily_block_index
    applied_count = len(sess.applied_topics)

    if tracking_mode == TrackingMode.WORK:
        work_block = (
            WorkBlockType(sess.work_block_type)
            if sess.work_block_type is not None
            else suggest_work_block_type(
                interruptions_count=sess.interruptions_count,
                duration_minutes=sess.duration_minutes,
                longest_focus_streak=ctx.continuity.longest_focus_streak_minutes,
                break_minutes=sess.break_minutes,
                paused_minutes=sess.paused_minutes,
            )
        )
        xp = calculate_work_session_xp(
            duration_minutes=sess.duration_minutes,
            timer_mode=TimerMode(sess.timer_mode),
            activities=[WorkActivityType(a) for a in sess.activities],
            work_block_type=work_block,
            ai_delegation_level=sess.ai_delegation_level,
            applied_topics_count=applied_count,
            prior_daily_minutes=ctx.prior_daily_minutes,
            perceived_effort=PerceivedEffort(sess.perceived_effort),
            interruptions_count=sess.interruptions_count,
            post_energy_level=sess.post_energy_level,
            continuity_bonuses_count=ctx.continuity.raw_continuity_bonuses,
            prior_daily_continuity_bonuses=ctx.prior_daily_continuity_bonuses,
        )
        sess.days_since_last_touch = None
        sess.was_in_optimal_window = False
        sess.avatar_xp_earned = xp.avatar_xp_earned
        sess.mastery_xp_earned = 0
        return

    assert sess.medium is not None
    xp = calculate_session_xp(
        duration_minutes=sess.duration_minutes,
        timer_mode=TimerMode(sess.timer_mode),
        activities=[ActivityType(a) for a in sess.activities],
        medium=StudyMedium(sess.medium),
        ai_delegation_level=sess.ai_delegation_level,
        delayed_recall_check=(
            DelayedRecallCheck(sess.delayed_recall_check)
            if sess.delayed_recall_check is not None
            else None
        ),
        was_in_optimal_window=False,
        daily_sequence_type=ctx.daily_sequence_type,
        same_topic_daily_block_index=ctx.same_topic_daily_block_index,
        applied_topics_count=applied_count,
        prior_daily_minutes=ctx.prior_daily_minutes,
        interleaved_bonus_already_awarded_today=ctx.interleaved_bonus_already_awarded_today,
        perceived_effort=PerceivedEffort(sess.perceived_effort),
        continuity_bonuses_count=ctx.continuity.raw_continuity_bonuses,
        prior_daily_continuity_bonuses=ctx.prior_daily_continuity_bonuses,
        has_flow_immersion=ctx.continuity.has_flow_immersion,
    )
    sess.days_since_last_touch = None
    sess.was_in_optimal_window = False
    sess.avatar_xp_earned = xp.avatar_xp_earned
    sess.mastery_xp_earned = xp.mastery_xp_earned


def replay_topic_state_before(
    db: Session,
    topic: Topic,
    *,
    session_date: date,
    start_time: time,
    exclude_session_id: int | None = None,
) -> tuple[float, float, datetime | None]:
    """Reproduce el estado DSR de un tema estrictamente antes de (session_date, start_time).

    Útil para `POST /api/sessions/preview` incluso al previsualizar sesiones con fecha pasada.
    Devuelve `(stability_days, difficulty, last_reviewed_at)`.
    """
    if topic.subject is not None and topic.subject.tracking_mode == TrackingMode.WORK.value:
        return DEFAULT_INITIAL_STABILITY_DAYS, DEFAULT_DIFFICULTY, None

    primary_stmt = select(StudySession).where(StudySession.topic_id == topic.id)
    transfer_stmt = (
        select(StudySession)
        .join(SessionAppliedTopic, SessionAppliedTopic.session_id == StudySession.id)
        .where(SessionAppliedTopic.topic_id == topic.id)
    )
    if exclude_session_id is not None:
        primary_stmt = primary_stmt.where(StudySession.id != exclude_session_id)
        transfer_stmt = transfer_stmt.where(StudySession.id != exclude_session_id)

    primary_sessions = list(db.scalars(primary_stmt).all())
    transfer_sessions = list(db.scalars(transfer_stmt).all())

    cutoff = (session_date, start_time)
    events: list[tuple[date, time, int, int, str, StudySession]] = []
    for s in primary_sessions:
        if (s.session_date, s.start_time) < cutoff:
            events.append((s.session_date, s.start_time, s.id, 0, "primary", s))
    for s in transfer_sessions:
        if (s.session_date, s.start_time) < cutoff:
            events.append((s.session_date, s.start_time, s.id, 1, "transfer", s))
    events.sort(key=lambda item: (item[0], item[1], item[2], item[3]))

    stability_days = DEFAULT_INITIAL_STABILITY_DAYS
    difficulty = DEFAULT_DIFFICULTY
    review_count = 0
    last_reviewed_at: datetime | None = None

    for _, _, _, _, kind, sess in events:
        if kind == "transfer":
            boosted = apply_transfer_boost(stability_days=stability_days, difficulty=difficulty)
            stability_days = boosted.stability_days
            difficulty = boosted.difficulty
            continue

        sess_dt = combine_session_datetime(sess.session_date, sess.start_time)
        delta_days: float | None = None
        if last_reviewed_at is not None:
            delta_days = max(0.0, round((sess_dt - last_reviewed_at).total_seconds() / 86400.0, 2))
        new_mem = update_topic_memory_state(
            stability_days=stability_days,
            difficulty=difficulty,
            review_count=review_count,
            progress_layer=ProgressLayer(sess.progress_layer),
            delayed_recall_check=(
                DelayedRecallCheck(sess.delayed_recall_check)
                if sess.delayed_recall_check is not None
                else None
            ),
            days_since_last_touch=delta_days,
        )
        stability_days = new_mem.stability_days
        difficulty = new_mem.difficulty
        review_count += 1
        if last_reviewed_at is None or sess_dt > last_reviewed_at:
            last_reviewed_at = sess_dt

    return stability_days, difficulty, last_reviewed_at


def recalculate_affected_state(
    db: Session,
    *,
    affected_dates: set[date],
    affected_topic_ids: set[int],
) -> None:
    """Recalcula de forma determinista sesiones en fechas afectadas y estado DSR de temas afectados."""
    db.flush()

    day_sessions = _load_sessions_for_dates(db, affected_dates)
    day_contexts = _compute_day_contexts_from_sessions(day_sessions)
    loaded_dates = set(affected_dates)

    # Cualquier tema de Estudio con sesiones en las fechas afectadas puede cambiar su mastery_xp
    all_topic_ids = set(affected_topic_ids)
    for sess in day_sessions:
        if sess.topic_id is not None:
            all_topic_ids.add(sess.topic_id)

    # 1. Actualizar sesiones en fechas afectadas que no serán reproducidas como tema de Estudio
    for sess in day_sessions:
        is_study_topic_session = (
            sess.topic_id is not None
            and (sess.subject is None or sess.subject.tracking_mode == TrackingMode.STUDY.value)
        )
        if not is_study_topic_session:
            _recompute_non_topic_session_xp(sess, day_contexts[sess.id])

    if not all_topic_ids:
        db.flush()
        return

    # 2. Reproducir historial cronológico completo de cada tema afectado
    topics = list(
        db.scalars(
            select(Topic)
            .options(selectinload(Topic.subject))
            .where(Topic.id.in_(all_topic_ids))
            .order_by(Topic.id.asc())
            .execution_options(populate_existing=True)
        ).all()
    )

    for topic in topics:
        if topic.subject is not None and topic.subject.tracking_mode == TrackingMode.WORK.value:
            topic.estimated_stability_days = DEFAULT_INITIAL_STABILITY_DAYS
            topic.empirical_difficulty = DEFAULT_DIFFICULTY
            topic.review_count = 0
            topic.mastery_xp = 0
            topic.mastery_tier = MasteryTier.SIN_INICIAR.value
            topic.last_reviewed_at = None
            continue

        primary_sessions = list(
            db.scalars(
                select(StudySession)
                .options(
                    selectinload(StudySession.subject),
                    selectinload(StudySession.applied_topics),
                )
                .where(StudySession.topic_id == topic.id)
                .execution_options(populate_existing=True)
            ).all()
        )
        transfer_sessions = list(
            db.scalars(
                select(StudySession)
                .join(SessionAppliedTopic, SessionAppliedTopic.session_id == StudySession.id)
                .where(SessionAppliedTopic.topic_id == topic.id)
                .execution_options(populate_existing=True)
            ).all()
        )

        # Cargar contexto diario faltante para las fechas de las sesiones primarias del tema
        missing_dates = {
            s.session_date for s in primary_sessions if s.session_date not in loaded_dates
        }
        if missing_dates:
            extra_sessions = _load_sessions_for_dates(db, missing_dates)
            day_contexts.update(_compute_day_contexts_from_sessions(extra_sessions))
            loaded_dates.update(missing_dates)

        events: list[tuple[date, time, int, int, str, StudySession]] = []
        for s in primary_sessions:
            events.append((s.session_date, s.start_time, s.id, 0, "primary", s))
        for s in transfer_sessions:
            events.append((s.session_date, s.start_time, s.id, 1, "transfer", s))
        events.sort(key=lambda item: (item[0], item[1], item[2], item[3]))

        stability_days = DEFAULT_INITIAL_STABILITY_DAYS
        difficulty = DEFAULT_DIFFICULTY
        review_count = 0
        mastery_xp = 0
        last_reviewed_at: datetime | None = None

        for _, _, _, _, kind, sess in events:
            if kind == "transfer":
                boosted = apply_transfer_boost(
                    stability_days=stability_days,
                    difficulty=difficulty,
                )
                stability_days = boosted.stability_days
                difficulty = boosted.difficulty
                mastery_xp += TRANSFER_MASTERY_XP_BONUS
                continue

            sess_dt = combine_session_datetime(sess.session_date, sess.start_time)
            delta_days: float | None = None
            was_in_optimal = False
            if last_reviewed_at is not None:
                delta_days = max(
                    0.0,
                    round((sess_dt - last_reviewed_at).total_seconds() / 86400.0, 2),
                )
                was_in_optimal = is_in_optimal_window(
                    days_since_last_touch=delta_days,
                    stability_days=stability_days,
                    target_exam_date=topic.target_exam_date,
                    reference_date=sess.session_date,
                )

            ctx = day_contexts[sess.id]
            recall = (
                DelayedRecallCheck(sess.delayed_recall_check)
                if sess.delayed_recall_check is not None
                else None
            )
            assert sess.medium is not None
            xp = calculate_session_xp(
                duration_minutes=sess.duration_minutes,
                timer_mode=TimerMode(sess.timer_mode),
                activities=[ActivityType(a) for a in sess.activities],
                medium=StudyMedium(sess.medium),
                ai_delegation_level=sess.ai_delegation_level,
                delayed_recall_check=recall,
                was_in_optimal_window=was_in_optimal,
                daily_sequence_type=ctx.daily_sequence_type,
                same_topic_daily_block_index=ctx.same_topic_daily_block_index,
                applied_topics_count=len(sess.applied_topics),
                prior_daily_minutes=ctx.prior_daily_minutes,
                interleaved_bonus_already_awarded_today=ctx.interleaved_bonus_already_awarded_today,
                perceived_effort=PerceivedEffort(sess.perceived_effort),
                continuity_bonuses_count=ctx.continuity.raw_continuity_bonuses,
                prior_daily_continuity_bonuses=ctx.prior_daily_continuity_bonuses,
                has_flow_immersion=ctx.continuity.has_flow_immersion,
            )

            sess.days_since_last_touch = delta_days
            sess.was_in_optimal_window = was_in_optimal
            sess.daily_sequence_type = ctx.daily_sequence_type.value
            sess.same_topic_daily_block_index = ctx.same_topic_daily_block_index
            sess.avatar_xp_earned = xp.avatar_xp_earned
            sess.mastery_xp_earned = xp.mastery_xp_earned

            new_mem = update_topic_memory_state(
                stability_days=stability_days,
                difficulty=difficulty,
                review_count=review_count,
                progress_layer=ProgressLayer(sess.progress_layer),
                delayed_recall_check=recall,
                days_since_last_touch=delta_days,
            )
            stability_days = new_mem.stability_days
            difficulty = new_mem.difficulty
            review_count += 1
            mastery_xp += xp.mastery_xp_earned
            if last_reviewed_at is None or sess_dt > last_reviewed_at:
                last_reviewed_at = sess_dt

        topic.estimated_stability_days = stability_days
        topic.empirical_difficulty = difficulty
        topic.review_count = review_count
        topic.mastery_xp = mastery_xp
        topic.mastery_tier = determine_mastery_tier(
            stability_days=stability_days,
            review_count=review_count,
            mastery_xp=mastery_xp,
        ).value
        topic.last_reviewed_at = last_reviewed_at

    db.flush()
