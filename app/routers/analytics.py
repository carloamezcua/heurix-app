"""Motor analítico unificado para el Espejo Analítico Visual (/api/analytics)."""

from __future__ import annotations

from collections import defaultdict
from datetime import date, datetime, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.domain import (
    TRANSFER_MASTERY_XP_BONUS,
    ActivityType,
    DailySequenceType,
    DelayedRecallCheck,
    MasteryTier,
    PerceivedEffort,
    ProgressLayer,
    StudyMedium,
    SubjectContext,
    TimerMode,
    TrackingMode,
    WorkBlockType,
    calculate_level_progress,
)
from app.models import StudySession, Subject, Topic
from app.routers.topics import compute_topic_live_metrics
from app.schemas import (
    AiAgencyBreakdownSchema,
    AnalyticsKpisSchema,
    AnalyticsSummaryResponse,
    AvatarProgressSchema,
    FluencyVsRetentionItemSchema,
    HeatmapCellSchema,
    OptimalReviewTopicSchema,
    SequenceAndMediumSummarySchema,
    StrategyRetentionMetricSchema,
    WeeklyConsistencySchema,
    WeeklyProgressLayerSchema,
)

router = APIRouter(prefix="/api/analytics", tags=["Analítica"])

TIME_SLOT_ORDER = {"Madrugada": 0, "Mañana": 1, "Tarde": 2, "Noche": 3}
RETENTION_SUCCESS = {DelayedRecallCheck.GOOD.value, DelayedRecallCheck.EFFORTFUL_OK.value}
REVIEW_MAP_CONTEXTS = {SubjectContext.ESCUELA.value, SubjectContext.CERTIFICACION.value}
WEEKLY_DAYS_GOAL = 4


def _iso_week_label(day: date) -> str:
    iso_year, iso_week, _ = day.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def _exact_four_bucket_percentages(counts: list[int]) -> list[float]:
    """Calcula 4 porcentajes con 1 decimal garantizando suma exacta de 100.0%."""
    total = sum(counts)
    if total <= 0:
        return [0.0, 0.0, 0.0, 0.0]

    raw = [(c / total) * 100.0 for c in counts]
    rounded = [round(val, 1) for val in raw]
    diff = round(100.0 - sum(rounded), 1)
    if diff != 0.0:
        # Ajustar residuo de redondeo sobre la categoría dominante (mayor valor bruto)
        max_idx = max(range(len(raw)), key=lambda i: raw[i])
        rounded[max_idx] = round(rounded[max_idx] + diff, 1)
    return rounded


def _build_next_revisit_outcomes(sessions: list[StudySession]) -> dict[int, bool]:
    """Enlaza cada sesión t0 con el resultado de evocación real al retomar el tema >= 1 día después."""
    by_topic: dict[int, list[StudySession]] = defaultdict(list)
    for session in sessions:
        if session.topic_id is not None:
            by_topic[session.topic_id].append(session)

    outcomes: dict[int, bool] = {}
    for topic_sessions in by_topic.values():
        ordered = sorted(
            topic_sessions,
            key=lambda s: (s.session_date, s.start_time, s.id),
        )
        for idx, current in enumerate(ordered):
            for nxt in ordered[idx + 1 :]:
                day_gap = (nxt.session_date - current.session_date).days
                if day_gap >= 1 and nxt.delayed_recall_check is not None:
                    outcomes[current.id] = nxt.delayed_recall_check in RETENTION_SUCCESS
                    break
    return outcomes


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def get_analytics_summary(
    subject_id: int | None = Query(default=None, ge=1),
    context: SubjectContext | None = Query(default=None),
    tracking_mode: TrackingMode | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: Session = Depends(get_db),
) -> AnalyticsSummaryResponse:
    """Devuelve KPIs globales, las 5 series del Dashboard y métricas de secuencia/soporte."""
    now_utc = datetime.now(timezone.utc)

    # 1. Consultar sesiones filtradas con relaciones necesarias
    stmt = select(StudySession).options(
        selectinload(StudySession.subject),
        selectinload(StudySession.topic),
        selectinload(StudySession.applied_topics),
    )
    joined_subject = False
    if subject_id is not None:
        stmt = stmt.where(StudySession.subject_id == subject_id)
    if context is not None:
        stmt = stmt.join(Subject, StudySession.subject_id == Subject.id).where(
            Subject.context == context.value
        )
        joined_subject = True
    if tracking_mode is not None:
        if not joined_subject:
            stmt = stmt.join(Subject, StudySession.subject_id == Subject.id)
        stmt = stmt.where(Subject.tracking_mode == tracking_mode.value)
    if date_from is not None:
        stmt = stmt.where(StudySession.session_date >= date_from)
    if date_to is not None:
        stmt = stmt.where(StudySession.session_date <= date_to)

    sessions = list(
        db.scalars(
            stmt.order_by(
                StudySession.session_date.asc(),
                StudySession.start_time.asc(),
                StudySession.id.asc(),
            )
        ).all()
    )
    study_sessions = [
        s
        for s in sessions
        if s.subject is None or s.subject.tracking_mode == TrackingMode.STUDY.value
    ]

    # 2. KPIs Globales
    total_sessions = len(sessions)
    total_minutes = sum(s.duration_minutes for s in sessions)
    consolidated_minutes = sum(
        s.duration_minutes
        for s in sessions
        if s.progress_layer
        in (
            ProgressLayer.CONSOLIDADO_GENERATIVO.value,
            ProgressLayer.TRABAJO_PROFUNDO.value,
        )
    )
    brain_first_count = sum(1 for s in sessions if s.ai_delegation_level in (0, 1))
    brain_first_rate_pct = (
        round((brain_first_count / total_sessions) * 100.0, 1) if total_sessions > 0 else None
    )

    recall_sessions = [s for s in sessions if s.delayed_recall_check is not None]
    recall_successes = sum(
        1 for s in recall_sessions if s.delayed_recall_check in RETENTION_SUCCESS
    )
    transfer_events = sum(len(s.applied_topics) for s in sessions)
    retention_denominator = len(recall_sessions) + transfer_events
    delayed_retention_rate_pct = (
        round(((recall_successes + transfer_events) / retention_denominator) * 100.0, 1)
        if retention_denominator > 0
        else None
    )

    current_iso_year, current_iso_week, _ = now_utc.date().isocalendar()
    active_days_this_week = len(
        {
            s.session_date
            for s in sessions
            if s.session_date.isocalendar()[:2] == (current_iso_year, current_iso_week)
        }
    )
    weekly_consistency = WeeklyConsistencySchema(
        active_days_this_week=active_days_this_week,
        weekly_days_goal=WEEKLY_DAYS_GOAL,
        goal_met=active_days_this_week >= WEEKLY_DAYS_GOAL,
    )

    total_avatar_xp = sum(s.avatar_xp_earned for s in sessions)
    level_info = calculate_level_progress(total_avatar_xp)
    avatar_progress = AvatarProgressSchema(
        level=int(level_info["level"]),
        total_xp=total_avatar_xp,
        current_level_xp=int(level_info["current_level_xp"]),
        xp_for_next_level=int(level_info["xp_for_next_level"]),
        xp_into_level=int(level_info["xp_into_level"]),
        progress_pct=float(level_info["progress_pct"]),
    )
    total_mastery_xp = (
        sum(s.mastery_xp_earned for s in sessions) + transfer_events * TRANSFER_MASTERY_XP_BONUS
    )

    kpis = AnalyticsKpisSchema(
        total_hours=round(total_minutes / 60.0, 2),
        consolidated_hours=round(consolidated_minutes / 60.0, 2),
        total_sessions=total_sessions,
        brain_first_rate_pct=brain_first_rate_pct,
        delayed_retention_rate_pct=delayed_retention_rate_pct,
        weekly_consistency=weekly_consistency,
        avatar_progress=avatar_progress,
        total_mastery_xp=total_mastery_xp,
    )

    # 3. Gráfica 1: Mapa de Calor Circadiano (Energía 1-5 × Franja Horaria)
    heatmap_buckets: dict[tuple[int, str], list[StudySession]] = defaultdict(list)
    for s in sessions:
        heatmap_buckets[(s.energy_level, s.time_slot)].append(s)

    heatmap_time_energy: list[HeatmapCellSchema] = []
    for (energy, slot), bucket in sorted(
        heatmap_buckets.items(),
        key=lambda kv: (kv[0][0], TIME_SLOT_ORDER.get(kv[0][1], 99)),
    ):
        deltas = [
            item.post_energy_level - item.energy_level
            for item in bucket
            if item.post_energy_level is not None
        ]
        heatmap_time_energy.append(
            HeatmapCellSchema(
                energy_level=energy,
                time_slot=slot,
                avg_duration_minutes=round(
                    sum(item.duration_minutes for item in bucket) / len(bucket), 1
                ),
                flow_rate_pct=round(
                    (
                        sum(
                            1
                            for item in bucket
                            if item.timer_mode == TimerMode.POMODORO_TO_FLOW.value
                            or item.work_block_type == WorkBlockType.PROFUNDO.value
                        )
                        / len(bucket)
                    )
                    * 100.0,
                    1,
                ),
                avg_energy_delta=round(sum(deltas) / len(deltas), 2) if deltas else None,
                session_count=len(bucket),
            )
        )

    # 4. Gráfica 2: Mapa de Ventana Óptima de Repaso (solo Estudio: Escuela y Certificación)
    optimal_review_map: list[OptimalReviewTopicSchema] = []
    if tracking_mode != TrackingMode.WORK:
        topic_stmt = (
            select(Topic)
            .join(Subject, Topic.subject_id == Subject.id)
            .options(selectinload(Topic.subject))
            .where(
                Subject.context.in_(REVIEW_MAP_CONTEXTS),
                Subject.tracking_mode == TrackingMode.STUDY.value,
                Topic.last_reviewed_at.is_not(None),
            )
        )
        if subject_id is not None:
            topic_stmt = topic_stmt.where(Topic.subject_id == subject_id)
        if context is not None:
            topic_stmt = topic_stmt.where(Subject.context == context.value)

        active_topics = list(db.scalars(topic_stmt).all())
        for topic in active_topics:
            days_since, retrievability_pct, in_optimal = compute_topic_live_metrics(topic, now_utc)
            optimal_review_map.append(
                OptimalReviewTopicSchema(
                    topic_id=topic.id,
                    topic_name=topic.name,
                    subject_id=topic.subject_id,
                    subject_name=topic.subject.name,
                    subject_color=topic.subject.color,
                    days_since_last_touch=days_since,
                    stability_days=topic.estimated_stability_days,
                    retrievability_pct=retrievability_pct,
                    in_optimal_window=in_optimal,
                    mastery_tier=MasteryTier(topic.mastery_tier),
                )
            )
        optimal_review_map.sort(
            key=lambda item: (
                not item.in_optimal_window,
                item.retrievability_pct if item.retrievability_pct is not None else 101.0,
            )
        )

    # 5. Gráfica 3: Sensación de Fluidez vs. Retención Real (Dumbbell por actividad de Estudio)
    revisit_outcomes = _build_next_revisit_outcomes(study_sessions)
    activity_total: dict[str, int] = defaultdict(int)
    activity_fluid: dict[str, int] = defaultdict(int)
    activity_revisits: dict[str, int] = defaultdict(int)
    activity_retained: dict[str, int] = defaultdict(int)

    for s in study_sessions:
        outcome = revisit_outcomes.get(s.id)
        for act in s.activities or []:
            activity_total[act] += 1
            if s.perceived_effort == PerceivedEffort.FLUIDA.value:
                activity_fluid[act] += 1
            if outcome is not None:
                activity_revisits[act] += 1
                if outcome:
                    activity_retained[act] += 1

    fluency_vs_retention_by_method: list[FluencyVsRetentionItemSchema] = []
    for act_enum in ActivityType:
        n_sess = activity_total.get(act_enum.value, 0)
        if n_sess == 0:
            continue
        n_rev = activity_revisits.get(act_enum.value, 0)
        fluency_vs_retention_by_method.append(
            FluencyVsRetentionItemSchema(
                activity=act_enum,
                fluency_rate_pct=round((activity_fluid[act_enum.value] / n_sess) * 100.0, 1),
                delayed_retention_rate_pct=(
                    round((activity_retained[act_enum.value] / n_rev) * 100.0, 1)
                    if n_rev > 0
                    else None
                ),
                n_sessions=n_sess,
                n_revisits=n_rev,
            )
        )

    # 6. Gráfica 4: Agencia e IA por materia y por semana ISO (100% Stacked Bar)
    subject_ai_minutes: dict[tuple[int, str], list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    subject_ai_counts: dict[tuple[int, str], int] = defaultdict(int)
    weekly_ai_minutes: dict[str, list[int]] = defaultdict(lambda: [0, 0, 0, 0])
    weekly_ai_counts: dict[str, int] = defaultdict(int)

    for s in sessions:
        subj_name = s.subject.name if s.subject is not None else f"Materia #{s.subject_id}"
        subj_key = (s.subject_id, subj_name)
        subject_ai_minutes[subj_key][s.ai_delegation_level] += s.duration_minutes
        subject_ai_counts[subj_key] += 1

        wk = _iso_week_label(s.session_date)
        weekly_ai_minutes[wk][s.ai_delegation_level] += s.duration_minutes
        weekly_ai_counts[wk] += 1

    ai_agency_by_subject: list[AiAgencyBreakdownSchema] = []
    for (sid, sname), mins_by_level in sorted(
        subject_ai_minutes.items(), key=lambda kv: kv[0][1].lower()
    ):
        pcts = _exact_four_bucket_percentages(mins_by_level)
        ai_agency_by_subject.append(
            AiAgencyBreakdownSchema(
                label=sname,
                subject_id=sid,
                level_0_pct=pcts[0],
                level_1_pct=pcts[1],
                level_2_pct=pcts[2],
                level_3_pct=pcts[3],
                total_minutes=sum(mins_by_level),
                session_count=subject_ai_counts[(sid, sname)],
            )
        )

    ai_agency_weekly: list[AiAgencyBreakdownSchema] = []
    for wk, mins_by_level in sorted(weekly_ai_minutes.items()):
        pcts = _exact_four_bucket_percentages(mins_by_level)
        ai_agency_weekly.append(
            AiAgencyBreakdownSchema(
                label=wk,
                subject_id=None,
                level_0_pct=pcts[0],
                level_1_pct=pcts[1],
                level_2_pct=pcts[2],
                level_3_pct=pcts[3],
                total_minutes=sum(mins_by_level),
                session_count=weekly_ai_counts[wk],
            )
        )

    # 7. Gráfica 5: Acumulación Semanal por Capas de Progreso (solo Estudio)
    weekly_layer_minutes: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for s in study_sessions:
        wk = _iso_week_label(s.session_date)
        weekly_layer_minutes[wk][s.progress_layer] += s.duration_minutes

    progress_accumulation_weekly = [
        WeeklyProgressLayerSchema(
            iso_week=wk,
            consolidado_generativo_hours=round(
                layers[ProgressLayer.CONSOLIDADO_GENERATIVO.value] / 60.0, 2
            ),
            construccion_andamiaje_hours=round(
                layers[ProgressLayer.CONSTRUCCION_ANDAMIAJE.value] / 60.0, 2
            ),
            pasivo_delegado_hours=round(layers[ProgressLayer.PASIVO_DELEGADO.value] / 60.0, 2),
        )
        for wk, layers in sorted(weekly_layer_minutes.items())
    ]

    # 8. Métricas base de secuencia diaria y soporte físico
    def _aggregate_strategy(
        categories: list[str],
        extractor,
    ) -> list[StrategyRetentionMetricSchema]:
        tot: dict[str, int] = defaultdict(int)
        rev: dict[str, int] = defaultdict(int)
        ret: dict[str, int] = defaultdict(int)
        for s in study_sessions:
            cat = extractor(s)
            if cat is None:
                continue
            tot[cat] += 1
            outcome = revisit_outcomes.get(s.id)
            if outcome is not None:
                rev[cat] += 1
                if outcome:
                    ret[cat] += 1

        items: list[StrategyRetentionMetricSchema] = []
        for cat in categories:
            n_sess = tot.get(cat, 0)
            if n_sess == 0:
                continue
            n_rev = rev.get(cat, 0)
            items.append(
                StrategyRetentionMetricSchema(
                    category=cat,
                    delayed_retention_rate_pct=(
                        round((ret[cat] / n_rev) * 100.0, 1) if n_rev > 0 else None
                    ),
                    n_revisits=n_rev,
                    n_sessions=n_sess,
                )
            )
        return items

    sequence_and_medium_summary = SequenceAndMediumSummarySchema(
        by_sequence=_aggregate_strategy(
            [seq.value for seq in DailySequenceType],
            lambda s: s.daily_sequence_type,
        ),
        by_medium=_aggregate_strategy(
            [med.value for med in StudyMedium],
            lambda s: s.medium,
        ),
    )

    return AnalyticsSummaryResponse(
        kpis=kpis,
        heatmap_time_energy=heatmap_time_energy,
        optimal_review_map=optimal_review_map,
        fluency_vs_retention_by_method=fluency_vs_retention_by_method,
        ai_agency_by_subject=ai_agency_by_subject,
        ai_agency_weekly=ai_agency_weekly,
        progress_accumulation_weekly=progress_accumulation_weekly,
        sequence_and_medium_summary=sequence_and_medium_summary,
    )
