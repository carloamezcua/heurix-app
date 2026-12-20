"""Servicio analítico modular para el Espejo Analítico Visual (/api/analytics)."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime

from sqlalchemy import exists, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.domain import (
    BREAK_PATTERN_LABELS,
    CONCENTRATION_MINUTE_BANDS,
    DAILY_CONTINUITY_BONUS_CAP,
    FOCUS_ANALYTICS_MIN_SESSIONS,
    TRANSFER_MASTERY_XP_BONUS,
    ActivityType,
    AiDesignMode,
    DailySequenceType,
    DelayedRecallCheck,
    MasteryTier,
    PerceivedEffort,
    ProcessingModality,
    ProgressLayer,
    StudyMedium,
    SubjectContext,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
    calculate_focus_efficiency_pct,
    calculate_level_progress,
    classify_break_pattern,
    classify_minute_band,
    evaluate_cognitive_debt,
    extract_first_block_events,
    is_timed_telemetry_session,
    normalize_tag_slug,
)
from app.models import SessionAppliedTopic, SessionTag, StudySession, Subject, Tag, Topic
from app.schemas import (
    AiAgencyBreakdownSchema,
    AiLatestWeekInsightSchema,
    AnalyticsInsightsSchema,
    AnalyticsKpisSchema,
    AnalyticsSummaryResponse,
    AvatarProgressSchema,
    BreakPatternOutcomeSchema,
    CognitiveDebtByAiModeSchema,
    CognitiveDebtHighlightSchema,
    CognitiveDebtSummarySchema,
    ConcentrationBandSchema,
    FluencyGapHighlightSchema,
    FluencyVsRetentionItemSchema,
    FocusAnalyticsInsightSchema,
    FocusAnalyticsSchema,
    FocusEfficiencyItemSchema,
    HeatmapCellSchema,
    LayersLatestWeekInsightSchema,
    OptimalReviewTopicSchema,
    SequenceAndMediumSummarySchema,
    StrategyRetentionMetricSchema,
    TodayPulseSchema,
    WeeklyConsistencySchema,
    WeeklyProgressLayerSchema,
    WorkActivitySummarySchema,
    WorkDailySaturationPointSchema,
    WorkFragmentationBucketSchema,
    WorkFragmentationInsightSchema,
    WorkSaturationInsightSchema,
)
from app.services.gamification_service import get_weekly_days_goal
from app.services.recalculation import compute_continuity_by_session_id
from app.services.topic_service import compute_topic_live_metrics
from app.time_utils import now_local

TIME_SLOT_ORDER = {"Madrugada": 0, "Mañana": 1, "Tarde": 2, "Noche": 3}
RETENTION_SUCCESS = {DelayedRecallCheck.GOOD.value, DelayedRecallCheck.EFFORTFUL_OK.value}
REVIEW_MAP_CONTEXTS = {SubjectContext.ESCUELA.value, SubjectContext.CERTIFICACION.value}
WEEKLY_DAYS_GOAL = 4


@dataclass(frozen=True, slots=True)
class AnalyticsFilters:
    """Filtros globales aplicables al resumen del dashboard."""

    subject_id: int | None = None
    context: SubjectContext | None = None
    tracking_mode: TrackingMode | None = None
    tag: str | None = None
    exclude_tag: str | None = None
    date_from: date | None = None
    date_to: date | None = None


def _iso_week_label(day: date) -> str:
    iso_year, iso_week, _ = day.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def _exact_bucket_percentages(counts: list[int]) -> list[float]:
    """Calcula porcentajes con 1 decimal garantizando suma exacta de 100.0%."""
    total = sum(counts)
    if total <= 0:
        return [0.0 for _ in counts]

    raw = [(c / total) * 100.0 for c in counts]
    rounded = [round(val, 1) for val in raw]
    diff = round(100.0 - sum(rounded), 1)
    if diff != 0.0:
        max_idx = max(range(len(raw)), key=lambda i: raw[i])
        rounded[max_idx] = round(rounded[max_idx] + diff, 1)
    return rounded


def _exact_four_bucket_percentages(counts: list[int]) -> list[float]:
    """Calcula 4 porcentajes con 1 decimal garantizando suma exacta de 100.0%."""
    return _exact_bucket_percentages(counts)


def _fetch_filtered_sessions(db: Session, filters: AnalyticsFilters) -> list[StudySession]:
    stmt = select(StudySession).options(
        selectinload(StudySession.subject),
        selectinload(StudySession.topic),
        selectinload(StudySession.applied_topics)
        .selectinload(SessionAppliedTopic.topic)
        .selectinload(Topic.subject),
    )
    joined_subject = False
    if filters.subject_id is not None:
        stmt = stmt.where(StudySession.subject_id == filters.subject_id)
    if filters.context is not None:
        stmt = stmt.join(Subject, StudySession.subject_id == Subject.id).where(
            Subject.context == filters.context.value
        )
        joined_subject = True
    if filters.tracking_mode is not None:
        if not joined_subject:
            stmt = stmt.join(Subject, StudySession.subject_id == Subject.id)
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
    if filters.date_from is not None:
        stmt = stmt.where(StudySession.session_date >= filters.date_from)
    if filters.date_to is not None:
        stmt = stmt.where(StudySession.session_date <= filters.date_to)

    return list(
        db.scalars(
            stmt.order_by(
                StudySession.session_date.asc(),
                StudySession.start_time.asc(),
                StudySession.id.asc(),
            )
        ).all()
    )


def _build_kpis(
    db: Session,
    *,
    sessions: list[StudySession],
    study_sessions: list[StudySession],
    work_sessions: list[StudySession],
    tracking_mode: TrackingMode | None,
    now_ref: datetime,
) -> AnalyticsKpisSchema:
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

    recall_sessions = [s for s in study_sessions if s.delayed_recall_check is not None]
    recall_successes = sum(
        1 for s in recall_sessions if s.delayed_recall_check in RETENTION_SUCCESS
    )
    study_transfer_events = sum(
        1
        for s in sessions
        for link in s.applied_topics
        if link.topic is not None
        and (
            link.topic.subject is None
            or link.topic.subject.tracking_mode == TrackingMode.STUDY.value
        )
    )
    retention_denominator = len(recall_sessions) + study_transfer_events
    delayed_retention_rate_pct = (
        round(((recall_successes + study_transfer_events) / retention_denominator) * 100.0, 1)
        if retention_denominator > 0 and tracking_mode != TrackingMode.WORK
        else None
    )

    # Consistencia semanal y Nivel de Avatar son SIEMPRE globales (identidad transversal)
    current_iso_year, current_iso_week, _ = now_ref.date().isocalendar()
    week_start = date.fromisocalendar(current_iso_year, current_iso_week, 1)
    week_end = date.fromisocalendar(current_iso_year, current_iso_week, 7)
    active_days_this_week = int(
        db.scalar(
            select(func.count(func.distinct(StudySession.session_date))).where(
                StudySession.session_date >= week_start,
                StudySession.session_date <= week_end,
            )
        )
        or 0
    )
    weekly_days_goal = get_weekly_days_goal(db)
    weekly_consistency = WeeklyConsistencySchema(
        active_days_this_week=active_days_this_week,
        weekly_days_goal=weekly_days_goal,
        goal_met=active_days_this_week >= weekly_days_goal,
    )

    total_avatar_xp = int(
        db.scalar(select(func.coalesce(func.sum(StudySession.avatar_xp_earned), 0))) or 0
    )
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
        sum(s.mastery_xp_earned for s in sessions)
        + study_transfer_events * TRANSFER_MASTERY_XP_BONUS
    )

    all_energy_deltas = [
        s.post_energy_level - s.energy_level
        for s in sessions
        if s.post_energy_level is not None
    ]
    avg_energy_delta = (
        round(sum(all_energy_deltas) / len(all_energy_deltas), 2) if all_energy_deltas else None
    )
    work_verified_agency_rate_pct = (
        round(
            (sum(1 for s in work_sessions if s.ai_delegation_level in (0, 1, 2)) / len(work_sessions))
            * 100.0,
            1,
        )
        if work_sessions
        else None
    )
    work_deep_block_rate_pct = (
        round(
            (
                sum(1 for s in work_sessions if s.work_block_type == WorkBlockType.PROFUNDO.value)
                / len(work_sessions)
            )
            * 100.0,
            1,
        )
        if work_sessions
        else None
    )

    return AnalyticsKpisSchema(
        total_hours=round(total_minutes / 60.0, 2),
        consolidated_hours=round(consolidated_minutes / 60.0, 2),
        total_sessions=total_sessions,
        brain_first_rate_pct=brain_first_rate_pct,
        delayed_retention_rate_pct=delayed_retention_rate_pct,
        weekly_consistency=weekly_consistency,
        avatar_progress=avatar_progress,
        total_mastery_xp=total_mastery_xp,
        avg_energy_delta=avg_energy_delta,
        work_verified_agency_rate_pct=work_verified_agency_rate_pct,
        work_deep_block_rate_pct=work_deep_block_rate_pct,
    )


def _build_heatmap(sessions: list[StudySession]) -> list[HeatmapCellSchema]:
    heatmap_buckets: dict[tuple[int, str], list[StudySession]] = defaultdict(list)
    for s in sessions:
        heatmap_buckets[(s.energy_level, s.time_slot)].append(s)

    cells: list[HeatmapCellSchema] = []
    for (energy, slot), bucket in sorted(
        heatmap_buckets.items(),
        key=lambda kv: (kv[0][0], TIME_SLOT_ORDER.get(kv[0][1], 99)),
    ):
        deltas = [
            item.post_energy_level - item.energy_level
            for item in bucket
            if item.post_energy_level is not None
        ]
        cells.append(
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
    return cells


def _build_optimal_review_map(
    db: Session,
    filters: AnalyticsFilters,
    study_sessions: list[StudySession],
    now_ref: datetime,
) -> list[OptimalReviewTopicSchema]:
    if filters.tracking_mode == TrackingMode.WORK:
        return []

    has_tag_filter = (filters.tag is not None and bool(filters.tag.strip())) or (
        filters.exclude_tag is not None and bool(filters.exclude_tag.strip())
    )
    tagged_study_topic_ids = {s.topic_id for s in study_sessions if s.topic_id is not None}
    if has_tag_filter and not tagged_study_topic_ids:
        return []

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
    if filters.subject_id is not None:
        topic_stmt = topic_stmt.where(Topic.subject_id == filters.subject_id)
    if filters.context is not None:
        topic_stmt = topic_stmt.where(Subject.context == filters.context.value)
    if has_tag_filter:
        topic_stmt = topic_stmt.where(Topic.id.in_(tagged_study_topic_ids))

    items: list[OptimalReviewTopicSchema] = []
    for topic in db.scalars(topic_stmt).all():
        days_since, retrievability_pct, in_optimal = compute_topic_live_metrics(topic, now_ref)
        items.append(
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
    items.sort(
        key=lambda item: (
            not item.in_optimal_window,
            item.retrievability_pct if item.retrievability_pct is not None else 101.0,
        )
    )
    return items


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


def _build_fluency_vs_retention(
    study_sessions: list[StudySession],
    revisit_outcomes: dict[int, bool],
) -> list[FluencyVsRetentionItemSchema]:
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

    items: list[FluencyVsRetentionItemSchema] = []
    for act_enum in ActivityType:
        n_sess = activity_total.get(act_enum.value, 0)
        if n_sess == 0:
            continue
        n_rev = activity_revisits.get(act_enum.value, 0)
        items.append(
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
    return items


def _build_ai_agency_breakdowns(
    sessions: list[StudySession],
) -> tuple[list[AiAgencyBreakdownSchema], list[AiAgencyBreakdownSchema]]:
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

    by_subject: list[AiAgencyBreakdownSchema] = []
    for (sid, sname), mins_by_level in sorted(
        subject_ai_minutes.items(), key=lambda kv: kv[0][1].lower()
    ):
        pcts = _exact_four_bucket_percentages(mins_by_level)
        by_subject.append(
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

    weekly: list[AiAgencyBreakdownSchema] = []
    for wk, mins_by_level in sorted(weekly_ai_minutes.items()):
        pcts = _exact_four_bucket_percentages(mins_by_level)
        weekly.append(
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

    return by_subject, weekly


def _build_weekly_progress_layers(
    study_sessions: list[StudySession],
) -> list[WeeklyProgressLayerSchema]:
    weekly_layer_minutes: dict[str, dict[str, int]] = defaultdict(lambda: defaultdict(int))
    for s in study_sessions:
        wk = _iso_week_label(s.session_date)
        weekly_layer_minutes[wk][s.progress_layer] += s.duration_minutes

    return [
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


def _aggregate_strategy(
    study_sessions: list[StudySession],
    revisit_outcomes: dict[int, bool],
    categories: list[str],
    extractor: Callable[[StudySession], str | None],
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


def _build_sequence_and_medium_summary(
    study_sessions: list[StudySession],
    revisit_outcomes: dict[int, bool],
) -> SequenceAndMediumSummarySchema:
    return SequenceAndMediumSummarySchema(
        by_sequence=_aggregate_strategy(
            study_sessions,
            revisit_outcomes,
            [seq.value for seq in DailySequenceType],
            lambda s: s.daily_sequence_type,
        ),
        by_medium=_aggregate_strategy(
            study_sessions,
            revisit_outcomes,
            [med.value for med in StudyMedium],
            lambda s: s.medium,
        ),
    )


def _build_work_fragmentation_impact(
    work_sessions: list[StudySession],
) -> list[WorkFragmentationBucketSchema]:
    frag_buckets: dict[str, list[StudySession]] = {
        "0 int.": [],
        "1–2 int.": [],
        "3+ int.": [],
    }
    for s in work_sessions:
        if s.interruptions_count == 0:
            frag_buckets["0 int."].append(s)
        elif s.interruptions_count <= 2:
            frag_buckets["1–2 int."].append(s)
        else:
            frag_buckets["3+ int."].append(s)

    items: list[WorkFragmentationBucketSchema] = []
    for label, bucket in frag_buckets.items():
        if not bucket:
            continue
        counts = [
            sum(1 for item in bucket if item.perceived_effort == PerceivedEffort.FLUIDA.value),
            sum(1 for item in bucket if item.perceived_effort == PerceivedEffort.RETADORA.value),
            sum(1 for item in bucket if item.perceived_effort == PerceivedEffort.PESADA.value),
            sum(1 for item in bucket if item.perceived_effort == PerceivedEffort.ME_ATORE.value),
        ]
        pcts = _exact_four_bucket_percentages(counts)
        deltas = [
            item.post_energy_level - item.energy_level
            for item in bucket
            if item.post_energy_level is not None
        ]
        items.append(
            WorkFragmentationBucketSchema(
                bucket_label=label,
                session_count=len(bucket),
                fluida_pct=pcts[0],
                retadora_pct=pcts[1],
                pesada_pct=pcts[2],
                me_atore_pct=pcts[3],
                avg_energy_delta=round(sum(deltas) / len(deltas), 2) if deltas else None,
            )
        )
    return items


def _build_work_daily_saturation(
    work_sessions: list[StudySession],
) -> list[WorkDailySaturationPointSchema]:
    work_by_day: dict[date, list[StudySession]] = defaultdict(list)
    for s in work_sessions:
        work_by_day[s.session_date].append(s)

    points: list[WorkDailySaturationPointSchema] = []
    for day, day_list in sorted(work_by_day.items()):
        total_work_mins = sum(item.duration_minutes for item in day_list)
        deep_mins = sum(
            item.duration_minutes
            for item in day_list
            if item.work_block_type == WorkBlockType.PROFUNDO.value
            or item.progress_layer == ProgressLayer.CONSOLIDADO_GENERATIVO.value
        )
        deltas = [
            item.post_energy_level - item.energy_level
            for item in day_list
            if item.post_energy_level is not None
        ]
        drain_or_stuck = sum(
            1
            for item in day_list
            if item.perceived_effort in (PerceivedEffort.PESADA.value, PerceivedEffort.ME_ATORE.value)
        )
        points.append(
            WorkDailySaturationPointSchema(
                session_date=day,
                deep_hours=round(deep_mins / 60.0, 2),
                total_work_hours=round(total_work_mins / 60.0, 2),
                session_count=len(day_list),
                avg_energy_delta=round(sum(deltas) / len(deltas), 2) if deltas else None,
                drain_or_stuck_rate_pct=round((drain_or_stuck / len(day_list)) * 100.0, 1),
            )
        )
    return points


def _build_work_activity_breakdown(
    work_sessions: list[StudySession],
) -> list[WorkActivitySummarySchema]:
    work_act_sessions: dict[str, list[StudySession]] = defaultdict(list)
    for s in work_sessions:
        for act in s.activities or []:
            work_act_sessions[act].append(s)

    items: list[WorkActivitySummarySchema] = []
    for act_enum in WorkActivityType:
        bucket = work_act_sessions.get(act_enum.value, [])
        if not bucket:
            continue
        deltas = [
            item.post_energy_level - item.energy_level
            for item in bucket
            if item.post_energy_level is not None
        ]
        items.append(
            WorkActivitySummarySchema(
                activity=act_enum,
                session_count=len(bucket),
                total_hours=round(sum(item.duration_minutes for item in bucket) / 60.0, 2),
                avg_energy_delta=round(sum(deltas) / len(deltas), 2) if deltas else None,
            )
        )
    return items


def _build_cognitive_debt_summary(
    study_sessions: list[StudySession],
    revisit_outcomes: dict[int, bool],
) -> CognitiveDebtSummarySchema:
    """Agrega deuda cognitiva y brecha intención IA vs. procesamiento solo en Estudio."""
    evaluated_scores: list[int] = []
    evaluated_gaps: list[bool] = []
    by_mode: dict[AiDesignMode, list[tuple[StudySession, int, bool]]] = defaultdict(list)

    for s in study_sessions:
        effective_mode: AiDesignMode | None = (
            AiDesignMode(s.ai_design_mode)
            if s.ai_design_mode is not None
            else (AiDesignMode.SIN_IA if s.ai_delegation_level == 0 else None)
        )
        assessment = evaluate_cognitive_debt(
            processing_modality=s.processing_modality,
            ai_design_mode=effective_mode,
            ai_delegation_level=s.ai_delegation_level,
            tracking_mode=TrackingMode.STUDY,
        )
        if assessment is None:
            continue

        evaluated_scores.append(assessment.score)
        evaluated_gaps.append(assessment.intention_processing_gap)
        if effective_mode is not None:
            by_mode[effective_mode].append((s, assessment.score, assessment.intention_processing_gap))

    n_evaluated = len(evaluated_scores)
    if n_evaluated == 0:
        return CognitiveDebtSummarySchema()

    rows: list[CognitiveDebtByAiModeSchema] = []
    for mode_enum in AiDesignMode:
        bucket = by_mode.get(mode_enum, [])
        if not bucket:
            continue
        counts = [
            sum(
                1
                for sess, _, _ in bucket
                if sess.processing_modality == ProcessingModality.EXTRACCION_ESFORZADA.value
            ),
            sum(
                1
                for sess, _, _ in bucket
                if sess.processing_modality == ProcessingModality.RECONOCIMIENTO_FLUIDO.value
            ),
            sum(
                1
                for sess, _, _ in bucket
                if sess.processing_modality == ProcessingModality.COPIA_PASIVA.value
            ),
        ]
        pcts = _exact_bucket_percentages(counts)
        revisits = [
            revisit_outcomes[sess.id]
            for sess, _, _ in bucket
            if sess.id in revisit_outcomes
        ]
        rows.append(
            CognitiveDebtByAiModeSchema(
                ai_design_mode=mode_enum,
                n_sessions=len(bucket),
                avg_debt_score=round(sum(score for _, score, _ in bucket) / len(bucket), 1),
                extraccion_pct=pcts[0],
                reconocimiento_pct=pcts[1],
                copia_pasiva_pct=pcts[2],
                intention_gap_rate_pct=round(
                    (sum(1 for _, _, gap in bucket if gap) / len(bucket)) * 100.0, 1
                ),
                delayed_retention_rate_pct=(
                    round((sum(1 for ok in revisits if ok) / len(revisits)) * 100.0, 1)
                    if revisits
                    else None
                ),
            )
        )

    return CognitiveDebtSummarySchema(
        n_evaluated=n_evaluated,
        overall_avg_debt_score=round(sum(evaluated_scores) / n_evaluated, 1),
        overall_gap_rate_pct=round(
            (sum(1 for gap in evaluated_gaps if gap) / n_evaluated) * 100.0, 1
        ),
        by_ai_design_mode=rows,
    )


def _build_insights(
    *,
    kpis: AnalyticsKpisSchema,
    heatmap: list[HeatmapCellSchema],
    optimal_review_map: list[OptimalReviewTopicSchema],
    fluency_vs_retention: list[FluencyVsRetentionItemSchema],
    ai_weekly: list[AiAgencyBreakdownSchema],
    progress_weekly: list[WeeklyProgressLayerSchema],
    work_fragmentation: list[WorkFragmentationBucketSchema],
    work_saturation: list[WorkDailySaturationPointSchema],
    cognitive_debt: CognitiveDebtSummarySchema,
) -> AnalyticsInsightsSchema:
    """Calcula resúmenes ipsativos en backend para evitar lógica analítica duplicada en JS."""
    optimal_candidates = [
        t
        for t in optimal_review_map
        if t.in_optimal_window or (t.retrievability_pct is not None and t.retrievability_pct < 65.0)
    ][:3]

    with_revisits = [
        item
        for item in fluency_vs_retention
        if item.delayed_retention_rate_pct is not None and item.fluency_rate_pct is not None
    ]
    fluency_highlight: FluencyGapHighlightSchema | None = None
    if with_revisits:
        biggest_gap = max(
            with_revisits,
            key=lambda i: (i.fluency_rate_pct or 0.0) - (i.delayed_retention_rate_pct or 0.0),
        )
        best_ret = max(
            with_revisits,
            key=lambda i: i.delayed_retention_rate_pct or 0.0,
        )
        gap_delta = (biggest_gap.fluency_rate_pct or 0.0) - (
            biggest_gap.delayed_retention_rate_pct or 0.0
        )
        fluency_highlight = FluencyGapHighlightSchema(
            biggest_gap_activity=biggest_gap.activity if gap_delta > 15.0 else None,
            biggest_gap_fluency_pct=biggest_gap.fluency_rate_pct if gap_delta > 15.0 else None,
            biggest_gap_retention_pct=(
                biggest_gap.delayed_retention_rate_pct if gap_delta > 15.0 else None
            ),
            best_retention_activity=best_ret.activity,
            best_retention_pct=best_ret.delayed_retention_rate_pct or 0.0,
        )

    circadian_peak = (
        max(
            heatmap,
            key=lambda c: c.avg_duration_minutes * min(c.session_count, 5),
        )
        if heatmap
        else None
    )

    ai_latest: AiLatestWeekInsightSchema | None = None
    if ai_weekly:
        latest_ai = ai_weekly[-1]
        ai_latest = AiLatestWeekInsightSchema(
            label=latest_ai.label,
            brain_first_pct=round(latest_ai.level_0_pct + latest_ai.level_1_pct, 1),
            global_brain_first_pct=kpis.brain_first_rate_pct,
        )

    layers_latest: LayersLatestWeekInsightSchema | None = None
    if progress_weekly:
        latest_wk = progress_weekly[-1]
        total_w = round(
            latest_wk.consolidado_generativo_hours
            + latest_wk.construccion_andamiaje_hours
            + latest_wk.pasivo_delegado_hours,
            2,
        )
        pct = (
            round((latest_wk.consolidado_generativo_hours / total_w) * 100)
            if total_w > 0
            else 0
        )
        layers_latest = LayersLatestWeekInsightSchema(
            iso_week=latest_wk.iso_week,
            consolidated_pct=pct,
            consolidated_hours=latest_wk.consolidado_generativo_hours,
            total_hours=total_w,
        )

    frag_summary: WorkFragmentationInsightSchema | None = None
    if work_fragmentation:
        total_n = sum(b.session_count for b in work_fragmentation)
        zero_bucket = next((b for b in work_fragmentation if b.bucket_label == "0 int."), None)
        high_bucket = next((b for b in work_fragmentation if b.bucket_label == "3+ int."), None)
        frag_summary = WorkFragmentationInsightSchema(
            zero_int_fluida_pct=zero_bucket.fluida_pct if zero_bucket is not None else None,
            high_int_heavy_or_stuck_pct=(
                round(high_bucket.pesada_pct + high_bucket.me_atore_pct, 1)
                if high_bucket is not None
                else None
            ),
            total_n=total_n,
            is_initial_sample=total_n < 15,
        )

    sat_days = [d for d in work_saturation if d.avg_energy_delta is not None]
    sat_summary: WorkSaturationInsightSchema | None = None
    if sat_days:
        under_eq = [d for d in sat_days if d.total_work_hours <= 4.0]
        over = [d for d in sat_days if d.total_work_hours > 4.0]
        sat_summary = WorkSaturationInsightSchema(
            under_or_eq_4h_avg_delta=(
                round(
                    sum(d.avg_energy_delta for d in under_eq if d.avg_energy_delta is not None)
                    / len(under_eq),
                    2,
                )
                if under_eq
                else None
            ),
            under_or_eq_4h_days=len(under_eq),
            over_4h_avg_delta=(
                round(
                    sum(d.avg_energy_delta for d in over if d.avg_energy_delta is not None)
                    / len(over),
                    2,
                )
                if over
                else None
            ),
            over_4h_days=len(over),
        )

    debt_highlight: CognitiveDebtHighlightSchema | None = None
    if (
        cognitive_debt.n_evaluated > 0
        and cognitive_debt.overall_avg_debt_score is not None
        and cognitive_debt.overall_gap_rate_pct is not None
    ):
        gap_modes = [
            row for row in cognitive_debt.by_ai_design_mode if row.intention_gap_rate_pct > 0
        ]
        highest_gap = (
            max(gap_modes, key=lambda r: (r.intention_gap_rate_pct, r.n_sessions))
            if gap_modes
            else None
        )
        best_ext = (
            max(
                cognitive_debt.by_ai_design_mode,
                key=lambda r: (r.extraccion_pct, r.n_sessions),
            )
            if cognitive_debt.by_ai_design_mode
            else None
        )
        debt_highlight = CognitiveDebtHighlightSchema(
            overall_avg_debt_score=cognitive_debt.overall_avg_debt_score,
            overall_gap_rate_pct=cognitive_debt.overall_gap_rate_pct,
            n_evaluated=cognitive_debt.n_evaluated,
            is_initial_sample=cognitive_debt.n_evaluated < 15,
            highest_gap_mode=highest_gap.ai_design_mode if highest_gap is not None else None,
            highest_gap_rate_pct=(
                highest_gap.intention_gap_rate_pct if highest_gap is not None else None
            ),
            best_extraction_mode=best_ext.ai_design_mode if best_ext is not None else None,
            best_extraction_pct=best_ext.extraccion_pct if best_ext is not None else None,
        )

    return AnalyticsInsightsSchema(
        optimal_review_candidates=optimal_candidates,
        fluency_gap_highlight=fluency_highlight,
        circadian_peak=circadian_peak,
        ai_latest_week=ai_latest,
        layers_latest_week=layers_latest,
        work_fragmentation_summary=frag_summary,
        work_saturation_summary=sat_summary,
        cognitive_debt_highlight=debt_highlight,
    )


def _build_focus_analytics(
    db: Session,
    sessions: list[StudySession],
) -> FocusAnalyticsSchema:
    """Calcula la analítica transversal de foco, concentración extrema y patrones de descanso (HU-016)."""
    global_timed_count = int(
        db.scalar(
            select(func.count(StudySession.id)).where(
                or_(
                    StudySession.pause_events.is_not(None),
                    StudySession.break_minutes.is_not(None),
                    StudySession.paused_minutes.is_not(None),
                )
            )
        )
        or 0
    )
    unlocked = global_timed_count >= FOCUS_ANALYTICS_MIN_SESSIONS

    continuity = compute_continuity_by_session_id(sessions)
    filtered_timed_count = 0
    timeline_count = 0
    clean_sessions_count = 0
    streaks: list[int] = []
    overall_efficiencies: list[float] = []

    band_order = [label for label, _, _ in CONCENTRATION_MINUTE_BANDS]
    distraction_counts: dict[str, int] = dict.fromkeys(band_order, 0)
    break_counts: dict[str, int] = dict.fromkeys(band_order, 0)

    eff_by_slot: dict[str, list[tuple[StudySession, float]]] = defaultdict(list)
    eff_by_subject: dict[tuple[int, str], list[tuple[StudySession, float]]] = defaultdict(list)

    pattern_order = ("chained", "planned_break", "continuous", "with_distractions")
    pattern_buckets: dict[str, list[tuple[StudySession, float | None]]] = {
        key: [] for key in pattern_order
    }

    for s in sessions:
        has_telemetry = is_timed_telemetry_session(
            s.break_minutes,
            s.paused_minutes,
            s.pause_events,
        )
        if not has_telemetry:
            continue
        filtered_timed_count += 1

        eff = calculate_focus_efficiency_pct(
            s.duration_minutes,
            s.break_minutes,
            s.paused_minutes,
        )
        if eff is not None:
            overall_efficiencies.append(eff)
            eff_by_slot[s.time_slot].append((s, eff))
            subj_name = s.subject.name if s.subject is not None else f"Espacio #{s.subject_id}"
            eff_by_subject[(s.subject_id, subj_name)].append((s, eff))

        metrics = continuity.get(s.id)
        sustained_cycles = metrics.sustained_cycles_count if metrics is not None else 0
        if metrics is not None and metrics.longest_focus_streak_minutes is not None:
            streaks.append(metrics.longest_focus_streak_minutes)

        if s.pause_events is not None:
            timeline_count += 1
            first_dist, first_brk = extract_first_block_events(s.duration_minutes, s.pause_events)
            if first_dist is not None:
                distraction_counts[classify_minute_band(first_dist)] += 1
            else:
                clean_sessions_count += 1
            if first_brk is not None:
                break_counts[classify_minute_band(first_brk)] += 1

        pattern_key = classify_break_pattern(
            sustained_cycles_count=sustained_cycles,
            break_minutes=s.break_minutes,
            paused_minutes=s.paused_minutes,
            pause_events=s.pause_events,
            interruptions_count=s.interruptions_count,
        )
        if pattern_key is not None:
            pattern_buckets[pattern_key].append((s, eff))

    concentration_bands: list[ConcentrationBandSchema] = []
    if timeline_count > 0:
        dist_pcts = _exact_bucket_percentages([distraction_counts[b] for b in band_order])
        brk_pcts = _exact_bucket_percentages([break_counts[b] for b in band_order])
        for idx, band in enumerate(band_order):
            concentration_bands.append(
                ConcentrationBandSchema(
                    band_label=band,
                    first_distraction_count=distraction_counts[band],
                    first_break_count=break_counts[band],
                    first_distraction_pct=dist_pcts[idx],
                    first_break_pct=brk_pcts[idx],
                )
            )

    efficiency_by_time_slot: list[FocusEfficiencyItemSchema] = []
    for slot in sorted(eff_by_slot.keys(), key=lambda k: TIME_SLOT_ORDER.get(k, 99)):
        entries = eff_by_slot[slot]
        n = len(entries)
        efficiency_by_time_slot.append(
            FocusEfficiencyItemSchema(
                label=slot,
                avg_focus_efficiency_pct=round(sum(e for _, e in entries) / n, 1),
                avg_net_minutes=round(sum(s.duration_minutes for s, _ in entries) / n, 1),
                avg_break_minutes=round(sum((s.break_minutes or 0) for s, _ in entries) / n, 1),
                avg_paused_minutes=round(sum((s.paused_minutes or 0) for s, _ in entries) / n, 1),
                session_count=n,
            )
        )

    efficiency_by_subject: list[FocusEfficiencyItemSchema] = []
    for (subj_id, subj_name), entries in eff_by_subject.items():
        n = len(entries)
        efficiency_by_subject.append(
            FocusEfficiencyItemSchema(
                label=subj_name,
                subject_id=subj_id,
                avg_focus_efficiency_pct=round(sum(e for _, e in entries) / n, 1),
                avg_net_minutes=round(sum(s.duration_minutes for s, _ in entries) / n, 1),
                avg_break_minutes=round(sum((s.break_minutes or 0) for s, _ in entries) / n, 1),
                avg_paused_minutes=round(sum((s.paused_minutes or 0) for s, _ in entries) / n, 1),
                session_count=n,
            )
        )
    efficiency_by_subject.sort(key=lambda item: (-item.session_count, -item.avg_focus_efficiency_pct))

    break_pattern_comparison: list[BreakPatternOutcomeSchema] = []
    for key in pattern_order:
        pattern_entries = pattern_buckets[key]
        if not pattern_entries:
            continue
        n = len(pattern_entries)
        deltas = [
            s.post_energy_level - s.energy_level
            for s, _ in pattern_entries
            if s.post_energy_level is not None
        ]
        effs = [e for _, e in pattern_entries if e is not None]
        fluida_count = sum(
            1 for s, _ in pattern_entries if s.perceived_effort == PerceivedEffort.FLUIDA.value
        )
        break_pattern_comparison.append(
            BreakPatternOutcomeSchema(
                pattern_key=key,
                label=BREAK_PATTERN_LABELS[key],
                session_count=n,
                avg_net_minutes=round(sum(s.duration_minutes for s, _ in pattern_entries) / n, 1),
                avg_energy_delta=round(sum(deltas) / len(deltas), 2) if deltas else None,
                fluida_pct=round((fluida_count / n) * 100.0, 1),
                avg_focus_efficiency_pct=round(sum(effs) / len(effs), 1) if effs else None,
            )
        )

    peak_dist = max(
        ((b, distraction_counts[b]) for b in band_order),
        key=lambda item: item[1],
        default=(None, 0),
    )
    peak_brk = max(
        ((b, break_counts[b]) for b in band_order),
        key=lambda item: item[1],
        default=(None, 0),
    )
    best_slot = (
        max(
            efficiency_by_time_slot,
            key=lambda item: (item.avg_focus_efficiency_pct, item.session_count),
        )
        if efficiency_by_time_slot
        else None
    )
    patterns_with_energy = [p for p in break_pattern_comparison if p.avg_energy_delta is not None]
    best_pattern: BreakPatternOutcomeSchema | None = None
    if patterns_with_energy:
        best_pattern = max(
            patterns_with_energy,
            key=lambda p: (
                p.avg_energy_delta if p.avg_energy_delta is not None else -99.0,
                p.fluida_pct,
                p.session_count,
            ),
        )
    elif break_pattern_comparison:
        best_pattern = max(
            break_pattern_comparison,
            key=lambda p: (p.fluida_pct, p.session_count),
        )

    insight = FocusAnalyticsInsightSchema(
        peak_distraction_band=peak_dist[0] if peak_dist[1] > 0 else None,
        peak_distraction_count=peak_dist[1],
        peak_break_band=peak_brk[0] if peak_brk[1] > 0 else None,
        peak_break_count=peak_brk[1],
        avg_longest_streak_minutes=(
            round(sum(streaks) / len(streaks), 1) if streaks else None
        ),
        clean_sessions_count=clean_sessions_count,
        best_efficiency_slot=best_slot.label if best_slot is not None else None,
        best_efficiency_slot_pct=(
            best_slot.avg_focus_efficiency_pct if best_slot is not None else None
        ),
        overall_focus_efficiency_pct=(
            round(sum(overall_efficiencies) / len(overall_efficiencies), 1)
            if overall_efficiencies
            else None
        ),
        best_pattern_label=best_pattern.label if best_pattern is not None else None,
        best_pattern_energy_delta=(
            best_pattern.avg_energy_delta if best_pattern is not None else None
        ),
        best_pattern_fluida_pct=best_pattern.fluida_pct if best_pattern is not None else None,
    )

    return FocusAnalyticsSchema(
        global_timed_sessions_count=global_timed_count,
        min_sessions_required=FOCUS_ANALYTICS_MIN_SESSIONS,
        unlocked=unlocked,
        filtered_timed_sessions_count=filtered_timed_count,
        timeline_sessions_count=timeline_count,
        concentration_bands=concentration_bands,
        efficiency_by_time_slot=efficiency_by_time_slot,
        efficiency_by_subject=efficiency_by_subject,
        break_pattern_comparison=break_pattern_comparison,
        insight=insight,
    )


def _build_today_pulse(db: Session, now_ref: datetime) -> TodayPulseSchema:
    """Calcula el pulso compacto global de 'Hoy' (sesiones, ciclos 3:1 y tiempo neto)."""
    today = now_ref.date()
    today_sessions = list(
        db.scalars(
            select(StudySession)
            .options(selectinload(StudySession.subject))
            .where(StudySession.session_date == today)
            .order_by(StudySession.start_time.asc(), StudySession.id.asc())
        ).all()
    )
    if not today_sessions:
        return TodayPulseSchema(date=today, continuity_bonuses_cap=DAILY_CONTINUITY_BONUS_CAP)

    continuity = compute_continuity_by_session_id(today_sessions)
    streaks = [
        m.longest_focus_streak_minutes
        for m in continuity.values()
        if m.longest_focus_streak_minutes is not None
    ]
    return TodayPulseSchema(
        date=today,
        sessions_count=len(today_sessions),
        sustained_cycles_count=sum(m.sustained_cycles_count for m in continuity.values()),
        net_minutes=sum(s.duration_minutes for s in today_sessions),
        longest_focus_streak_minutes=max(streaks) if streaks else None,
        continuity_bonuses_used=sum(m.continuity_bonuses_awarded for m in continuity.values()),
        continuity_bonuses_cap=DAILY_CONTINUITY_BONUS_CAP,
    )


def get_analytics_summary(
    db: Session,
    filters: AnalyticsFilters,
    *,
    now_ref: datetime | None = None,
) -> AnalyticsSummaryResponse:
    """Devuelve KPIs globales, series de Estudio y series de Trabajo (sin duplicación)."""
    effective_now = now_ref or now_local()
    sessions = _fetch_filtered_sessions(db, filters)
    study_sessions = [
        s
        for s in sessions
        if s.subject is None or s.subject.tracking_mode == TrackingMode.STUDY.value
    ]
    work_sessions = [
        s
        for s in sessions
        if s.subject is not None and s.subject.tracking_mode == TrackingMode.WORK.value
    ]

    revisit_outcomes = _build_next_revisit_outcomes(study_sessions)
    ai_by_subject, ai_weekly = _build_ai_agency_breakdowns(sessions)
    kpis = _build_kpis(
        db,
        sessions=sessions,
        study_sessions=study_sessions,
        work_sessions=work_sessions,
        tracking_mode=filters.tracking_mode,
        now_ref=effective_now,
    )
    today_pulse = _build_today_pulse(db, effective_now)
    heatmap = _build_heatmap(sessions)
    optimal_review_map = _build_optimal_review_map(db, filters, study_sessions, effective_now)
    fluency_vs_retention = _build_fluency_vs_retention(study_sessions, revisit_outcomes)
    progress_weekly = _build_weekly_progress_layers(study_sessions)
    work_fragmentation = _build_work_fragmentation_impact(sessions)
    work_saturation = _build_work_daily_saturation(sessions)
    work_activity_breakdown = _build_work_activity_breakdown(work_sessions)
    cognitive_debt = _build_cognitive_debt_summary(study_sessions, revisit_outcomes)
    focus_analytics = _build_focus_analytics(db, sessions)

    return AnalyticsSummaryResponse(
        kpis=kpis,
        today_pulse=today_pulse,
        heatmap_time_energy=heatmap,
        optimal_review_map=optimal_review_map,
        fluency_vs_retention_by_method=fluency_vs_retention,
        ai_agency_by_subject=ai_by_subject,
        ai_agency_weekly=ai_weekly,
        progress_accumulation_weekly=progress_weekly,
        sequence_and_medium_summary=_build_sequence_and_medium_summary(
            study_sessions, revisit_outcomes
        ),
        work_fragmentation_impact=work_fragmentation,
        work_daily_saturation=work_saturation,
        work_activity_breakdown=work_activity_breakdown,
        cognitive_debt_summary=cognitive_debt,
        focus_analytics=focus_analytics,
        insights=_build_insights(
            kpis=kpis,
            heatmap=heatmap,
            optimal_review_map=optimal_review_map,
            fluency_vs_retention=fluency_vs_retention,
            ai_weekly=ai_weekly,
            progress_weekly=progress_weekly,
            work_fragmentation=work_fragmentation,
            work_saturation=work_saturation,
            cognitive_debt=cognitive_debt,
        ),
    )
