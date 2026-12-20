"""Contratos Pydantic v2 de entrada, actualización y salida para Heurix API."""

from __future__ import annotations

from datetime import date, datetime, time
import re
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from app.domain import (
    DAILY_CONTINUITY_BONUS_CAP,
    FOCUS_ANALYTICS_MIN_SESSIONS,
    ActivityType,
    AiDesignMode,
    CognitiveDebtRisk,
    DailySequenceType,
    DelayedRecallCheck,
    MasteryTier,
    PauseEventType,
    PerceivedEffort,
    ProcessingModality,
    ProgressLayer,
    StudyMedium,
    SubjectContext,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
    normalize_tag_slug,
)
from app.gamification import (
    AchievementBranch,
    CosmeticCategory,
    CurrencyCode,
    ItemRarity,
    LedgerSourceType,
    UnlockSource,
)

SessionActivity = ActivityType | WorkActivityType
HEX_COLOR_REGEX = re.compile(r"^#[0-9A-Fa-f]{6}$")
MAX_TAGS_PER_SESSION = 5


def _validate_tag_list(raw_tags: list[str]) -> list[str]:
    normalized: list[str] = []
    seen: set[str] = set()
    for raw in raw_tags:
        slug = normalize_tag_slug(raw)
        if slug not in seen:
            seen.add(slug)
            normalized.append(slug)
    if len(normalized) > MAX_TAGS_PER_SESSION:
        raise ValueError(f"Máximo {MAX_TAGS_PER_SESSION} etiquetas por sesión.")
    return normalized


def _validate_hex_color(value: str) -> str:
    if not HEX_COLOR_REGEX.match(value):
        raise ValueError("El color debe ser un valor hexadecimal válido (#RRGGBB).")
    return value.lower()


def _validate_non_empty_name(value: str) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise ValueError("El nombre no puede estar vacío.")
    return cleaned


def _validate_activities(activities: list[SessionActivity]) -> list[SessionActivity]:
    if not (1 <= len(activities) <= 2):
        raise ValueError("Debe seleccionar entre 1 y 2 actividades por sesión.")
    if len(set(activities)) != len(activities):
        raise ValueError("No se permiten actividades duplicadas en la misma sesión.")
    return activities


# ---------------------------------------------------------------------------
# Materias / Proyectos
# ---------------------------------------------------------------------------


class SubjectCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)
    context: SubjectContext
    tracking_mode: TrackingMode = Field(default=TrackingMode.STUDY)
    color: str = Field(default="#6366f1")
    weekly_goal_hours: float = Field(..., gt=0, le=168)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _validate_non_empty_name(value)

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str) -> str:
        return _validate_hex_color(value)


class SubjectUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    context: SubjectContext | None = None
    tracking_mode: TrackingMode | None = None
    color: str | None = None
    weekly_goal_hours: float | None = Field(default=None, gt=0, le=168)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        return _validate_non_empty_name(value) if value is not None else None

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str | None) -> str | None:
        return _validate_hex_color(value) if value is not None else None


class TopicResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    subject_name: str | None = None
    subject_context: SubjectContext | None = None
    subject_tracking_mode: TrackingMode | None = None
    subject_color: str | None = None
    name: str
    parent_topic_id: int | None
    merged_aliases: list[str]
    target_exam_date: date | None
    last_reviewed_at: datetime | None
    estimated_stability_days: float
    empirical_difficulty: float
    review_count: int
    mastery_xp: int
    mastery_tier: MasteryTier
    days_since_last_touch: float | None = None
    retrievability_pct: float | None = None
    in_optimal_window: bool = False
    applied_sessions_count: int = 0
    created_at: datetime


class SubjectResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    context: SubjectContext
    tracking_mode: TrackingMode = TrackingMode.STUDY
    color: str
    weekly_goal_hours: float
    created_at: datetime
    topics: list[TopicResponse] = Field(default_factory=list)


class SubjectSummaryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    context: SubjectContext
    tracking_mode: TrackingMode = TrackingMode.STUDY
    color: str
    weekly_goal_hours: float
    created_at: datetime
    topic_count: int
    session_count: int
    total_hours: float
    consolidated_hours: float
    brain_first_rate_pct: float | None


# ---------------------------------------------------------------------------
# Temas / Hitos
# ---------------------------------------------------------------------------


class TopicCreate(BaseModel):
    subject_id: int = Field(..., ge=1)
    name: str = Field(..., min_length=1, max_length=160)
    parent_topic_id: int | None = Field(default=None, ge=1)
    target_exam_date: date | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _validate_non_empty_name(value)


class TopicUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=160)
    parent_topic_id: int | None = Field(default=None, ge=1)
    target_exam_date: date | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        return _validate_non_empty_name(value) if value is not None else None


class TopicMergeRequest(BaseModel):
    source_topic_id: int = Field(..., ge=1)


class TopicRecallStatusResponse(BaseModel):
    topic_id: int
    topic_name: str
    subject_id: int
    subject_context: SubjectContext
    subject_tracking_mode: TrackingMode = TrackingMode.STUDY
    show_recall_check: bool
    days_since_last_touch: float | None
    retrievability_pct: float | None
    in_optimal_window: bool
    estimated_stability_days: float
    review_count: int


# ---------------------------------------------------------------------------
# Etiquetas transversales (#tags)
# ---------------------------------------------------------------------------


class TagCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=60)
    color: str = Field(default="#7aa2f7")

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip().lstrip("#").strip()
        if not cleaned:
            raise ValueError("El nombre de la etiqueta no puede estar vacío.")
        normalize_tag_slug(cleaned)
        return cleaned

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str) -> str:
        return _validate_hex_color(value)


class TagUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=60)
    color: str | None = None
    merge_if_exists: bool = False

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().lstrip("#").strip()
        if not cleaned:
            raise ValueError("El nombre de la etiqueta no puede estar vacío.")
        normalize_tag_slug(cleaned)
        return cleaned

    @field_validator("color")
    @classmethod
    def validate_color(cls, value: str | None) -> str | None:
        return _validate_hex_color(value) if value is not None else None


class TagBrief(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    color: str


class TagSummaryResponse(TagBrief):
    session_count: int = 0


class TagUpdateResponse(TagSummaryResponse):
    merged_into_existing: bool = False


# ---------------------------------------------------------------------------
# Sesiones (Estudio y Trabajo)
# ---------------------------------------------------------------------------


class PauseEventSchema(BaseModel):
    type: PauseEventType
    at_net_min: int = Field(..., ge=0)
    duration_sec: int = Field(default=0, ge=0)


class SessionCreate(BaseModel):
    subject_id: int = Field(..., ge=1)
    topic_id: int | None = Field(default=None, ge=1)
    session_date: date
    start_time: time
    end_time: time
    actual_end_time: time | None = None
    timer_mode: TimerMode
    breaks_taken: int = Field(default=0, ge=0)
    break_minutes: int | None = Field(default=None, ge=0)
    paused_minutes: int | None = Field(default=None, ge=0)
    pause_events: list[PauseEventSchema] | None = None
    interruptions_count: int = Field(default=0, ge=0)
    energy_level: int = Field(..., ge=1, le=5)
    post_energy_level: int | None = Field(default=None, ge=1, le=5)
    work_block_type: WorkBlockType | None = None
    delayed_recall_check: DelayedRecallCheck | None = None
    activities: list[SessionActivity]
    medium: StudyMedium | None = None
    ai_delegation_level: int = Field(..., ge=0, le=3)
    ai_design_mode: AiDesignMode | None = None
    processing_modality: ProcessingModality | None = None
    perceived_effort: PerceivedEffort
    applied_topic_ids: list[int] = Field(default_factory=list)
    tags: list[str] = Field(default_factory=list)
    notes: str | None = Field(default=None, max_length=2000)
    experimental_modules: dict[str, Any] = Field(default_factory=dict)

    @field_validator("activities")
    @classmethod
    def validate_activities(cls, value: list[SessionActivity]) -> list[SessionActivity]:
        return _validate_activities(value)

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str]) -> list[str]:
        return _validate_tag_list(value)

    @field_validator("applied_topic_ids")
    @classmethod
    def validate_applied_topic_ids(cls, value: list[int]) -> list[int]:
        if any(topic_id < 1 for topic_id in value):
            raise ValueError("Todos los IDs en applied_topic_ids deben ser >= 1.")
        return list(dict.fromkeys(value))

    @model_validator(mode="after")
    def validate_times_and_transfers(self) -> SessionCreate:
        if self.start_time.hour == self.end_time.hour and self.start_time.minute == self.end_time.minute:
            raise ValueError("start_time y end_time no pueden ser iguales (duración > 0 min).")
        if self.topic_id is not None and self.topic_id in self.applied_topic_ids:
            raise ValueError("Un tema no puede enlazarse a sí mismo en applied_topic_ids.")
        return self


class SessionUpdate(BaseModel):
    subject_id: int | None = Field(default=None, ge=1)
    topic_id: int | None = Field(default=None, ge=1)
    session_date: date | None = None
    start_time: time | None = None
    end_time: time | None = None
    actual_end_time: time | None = None
    timer_mode: TimerMode | None = None
    breaks_taken: int | None = Field(default=None, ge=0)
    break_minutes: int | None = Field(default=None, ge=0)
    paused_minutes: int | None = Field(default=None, ge=0)
    pause_events: list[PauseEventSchema] | None = None
    interruptions_count: int | None = Field(default=None, ge=0)
    energy_level: int | None = Field(default=None, ge=1, le=5)
    post_energy_level: int | None = Field(default=None, ge=1, le=5)
    work_block_type: WorkBlockType | None = None
    delayed_recall_check: DelayedRecallCheck | None = None
    activities: list[SessionActivity] | None = None
    medium: StudyMedium | None = None
    ai_delegation_level: int | None = Field(default=None, ge=0, le=3)
    ai_design_mode: AiDesignMode | None = None
    processing_modality: ProcessingModality | None = None
    perceived_effort: PerceivedEffort | None = None
    applied_topic_ids: list[int] | None = None
    tags: list[str] | None = None
    notes: str | None = Field(default=None, max_length=2000)
    experimental_modules: dict[str, Any] | None = None

    @field_validator("activities")
    @classmethod
    def validate_activities(cls, value: list[SessionActivity] | None) -> list[SessionActivity] | None:
        return _validate_activities(value) if value is not None else None

    @field_validator("tags")
    @classmethod
    def validate_tags(cls, value: list[str] | None) -> list[str] | None:
        return _validate_tag_list(value) if value is not None else None

    @field_validator("applied_topic_ids")
    @classmethod
    def validate_applied_topic_ids(cls, value: list[int] | None) -> list[int] | None:
        if value is None:
            return None
        if any(topic_id < 1 for topic_id in value):
            raise ValueError("Todos los IDs en applied_topic_ids deben ser >= 1.")
        return list(dict.fromkeys(value))

    @model_validator(mode="after")
    def validate_times(self) -> SessionUpdate:
        if (
            self.start_time is not None
            and self.end_time is not None
            and self.start_time.hour == self.end_time.hour
            and self.start_time.minute == self.end_time.minute
        ):
            raise ValueError("start_time y end_time no pueden ser iguales (duración > 0 min).")
        return self


class SessionPreviewRequest(BaseModel):
    subject_id: int = Field(..., ge=1)
    topic_id: int | None = Field(default=None, ge=1)
    session_date: date
    start_time: time
    end_time: time
    actual_end_time: time | None = None
    timer_mode: TimerMode
    break_minutes: int | None = Field(default=None, ge=0)
    paused_minutes: int | None = Field(default=None, ge=0)
    pause_events: list[PauseEventSchema] | None = None
    interruptions_count: int = Field(default=0, ge=0)
    work_block_type: WorkBlockType | None = None
    delayed_recall_check: DelayedRecallCheck | None = None
    activities: list[SessionActivity]
    medium: StudyMedium | None = None
    ai_delegation_level: int = Field(..., ge=0, le=3)
    ai_design_mode: AiDesignMode | None = None
    processing_modality: ProcessingModality | None = None
    perceived_effort: PerceivedEffort | None = None
    applied_topic_ids: list[int] = Field(default_factory=list)

    @field_validator("activities")
    @classmethod
    def validate_activities(cls, value: list[SessionActivity]) -> list[SessionActivity]:
        return _validate_activities(value)

    @field_validator("applied_topic_ids")
    @classmethod
    def validate_applied_topic_ids(cls, value: list[int]) -> list[int]:
        if any(topic_id < 1 for topic_id in value):
            raise ValueError("Todos los IDs en applied_topic_ids deben ser >= 1.")
        return list(dict.fromkeys(value))

    @model_validator(mode="after")
    def validate_times(self) -> SessionPreviewRequest:
        if self.start_time.hour == self.end_time.hour and self.start_time.minute == self.end_time.minute:
            raise ValueError("start_time y end_time no pueden ser iguales (duración > 0 min).")
        if self.topic_id is not None and self.topic_id in self.applied_topic_ids:
            raise ValueError("Un tema no puede enlazarse a sí mismo en applied_topic_ids.")
        return self


class SessionPreviewResponse(BaseModel):
    tracking_mode: TrackingMode = TrackingMode.STUDY
    work_block_type: WorkBlockType | None = None
    duration_minutes: int
    time_slot: str
    daily_sequence_type: DailySequenceType
    same_topic_daily_block_index: int
    progress_layer: ProgressLayer
    days_since_last_touch: float | None
    was_in_optimal_window: bool
    longest_focus_streak_minutes: int | None = None
    sustained_cycles_count: int = 0
    has_flow_immersion: bool = False
    continuity_bonuses_awarded: int = 0
    avatar_xp_earned: int
    mastery_xp_earned: int


class AppliedTopicBrief(BaseModel):
    id: int
    name: str
    subject_id: int
    subject_name: str | None = None


class SessionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    subject_id: int
    subject_name: str | None = None
    subject_context: SubjectContext | None = None
    subject_tracking_mode: TrackingMode | None = None
    subject_color: str | None = None
    topic_id: int | None
    topic_name: str | None = None
    session_date: date
    start_time: time
    end_time: time
    actual_end_time: time | None = None
    duration_minutes: int
    time_slot: str
    timer_mode: TimerMode
    breaks_taken: int
    break_minutes: int | None = None
    paused_minutes: int | None = None
    pause_events: list[PauseEventSchema] | None = None
    focus_efficiency_pct: float | None = None
    longest_focus_streak_minutes: int | None = None
    sustained_cycles_count: int = 0
    inter_session_cycle: bool = False
    has_flow_immersion: bool = False
    interruptions_count: int
    energy_level: int
    post_energy_level: int | None = None
    energy_delta: int | None = None
    work_block_type: WorkBlockType | None = None
    delayed_recall_check: DelayedRecallCheck | None
    days_since_last_touch: float | None
    was_in_optimal_window: bool
    activities: list[SessionActivity]
    medium: StudyMedium | None
    ai_delegation_level: int
    ai_design_mode: AiDesignMode | None = None
    processing_modality: ProcessingModality | None = None
    cognitive_debt_score: int | None = None
    cognitive_debt_risk: CognitiveDebtRisk | None = None
    intention_processing_gap: bool = False
    perceived_effort: PerceivedEffort
    daily_sequence_type: DailySequenceType
    same_topic_daily_block_index: int
    progress_layer: ProgressLayer
    avatar_xp_earned: int
    mastery_xp_earned: int
    notes: str | None
    experimental_modules: dict[str, Any]
    applied_topics: list[AppliedTopicBrief] = Field(default_factory=list)
    tags: list[TagBrief] = Field(default_factory=list)
    gamification_delta: SessionGamificationDeltaSchema | None = None
    created_at: datetime


class SessionsSummaryResponse(BaseModel):
    total_sessions: int = 0
    total_net_minutes: int = 0
    sustained_cycles_total: int = 0
    avg_duration_minutes: float | None = None
    avg_longest_focus_streak_minutes: float | None = None
    longest_focus_streak_sample_count: int = 0
    avg_focus_efficiency_pct: float | None = None
    focus_efficiency_sample_count: int = 0


class LatestSessionNoteResponse(BaseModel):
    has_note: bool = False
    session_id: int | None = None
    session_date: date | None = None
    subject_id: int | None = None
    topic_id: int | None = None
    topic_name: str | None = None
    notes: str | None = None


# ---------------------------------------------------------------------------
# Analítica del Espejo Visual (/api/analytics/summary)
# ---------------------------------------------------------------------------


class WeeklyConsistencySchema(BaseModel):
    active_days_this_week: int
    weekly_days_goal: int = 4
    goal_met: bool


class AvatarProgressSchema(BaseModel):
    level: int
    total_xp: int
    current_level_xp: int
    xp_for_next_level: int
    xp_into_level: int
    progress_pct: float


class AnalyticsKpisSchema(BaseModel):
    total_hours: float
    consolidated_hours: float
    total_sessions: int
    brain_first_rate_pct: float | None
    delayed_retention_rate_pct: float | None
    weekly_consistency: WeeklyConsistencySchema
    avatar_progress: AvatarProgressSchema
    total_mastery_xp: int
    avg_energy_delta: float | None = None
    work_verified_agency_rate_pct: float | None = None
    work_deep_block_rate_pct: float | None = None


class HeatmapCellSchema(BaseModel):
    energy_level: int
    time_slot: str
    avg_duration_minutes: float
    flow_rate_pct: float
    avg_energy_delta: float | None = None
    session_count: int


class OptimalReviewTopicSchema(BaseModel):
    topic_id: int
    topic_name: str
    subject_id: int
    subject_name: str
    subject_color: str
    days_since_last_touch: float | None
    stability_days: float
    retrievability_pct: float | None
    in_optimal_window: bool
    mastery_tier: MasteryTier


class FluencyVsRetentionItemSchema(BaseModel):
    activity: ActivityType
    fluency_rate_pct: float | None
    delayed_retention_rate_pct: float | None
    n_sessions: int
    n_revisits: int


class AiAgencyBreakdownSchema(BaseModel):
    label: str
    subject_id: int | None = None
    level_0_pct: float
    level_1_pct: float
    level_2_pct: float
    level_3_pct: float
    total_minutes: int
    session_count: int


class WeeklyProgressLayerSchema(BaseModel):
    iso_week: str
    consolidado_generativo_hours: float
    construccion_andamiaje_hours: float
    pasivo_delegado_hours: float


class StrategyRetentionMetricSchema(BaseModel):
    category: str
    delayed_retention_rate_pct: float | None
    n_revisits: int
    n_sessions: int


class SequenceAndMediumSummarySchema(BaseModel):
    by_sequence: list[StrategyRetentionMetricSchema]
    by_medium: list[StrategyRetentionMetricSchema]


class WorkFragmentationBucketSchema(BaseModel):
    bucket_label: str
    session_count: int
    fluida_pct: float
    retadora_pct: float
    pesada_pct: float
    me_atore_pct: float
    avg_energy_delta: float | None = None


class WorkDailySaturationPointSchema(BaseModel):
    session_date: date
    deep_hours: float
    total_work_hours: float
    session_count: int
    avg_energy_delta: float | None = None
    drain_or_stuck_rate_pct: float


class WorkActivitySummarySchema(BaseModel):
    activity: WorkActivityType
    session_count: int
    total_hours: float
    avg_energy_delta: float | None = None


class FluencyGapHighlightSchema(BaseModel):
    biggest_gap_activity: ActivityType | None = None
    biggest_gap_fluency_pct: float | None = None
    biggest_gap_retention_pct: float | None = None
    best_retention_activity: ActivityType
    best_retention_pct: float


class AiLatestWeekInsightSchema(BaseModel):
    label: str
    brain_first_pct: float
    global_brain_first_pct: float | None = None


class LayersLatestWeekInsightSchema(BaseModel):
    iso_week: str
    consolidated_pct: int
    consolidated_hours: float
    total_hours: float


class WorkFragmentationInsightSchema(BaseModel):
    zero_int_fluida_pct: float | None = None
    high_int_heavy_or_stuck_pct: float | None = None
    total_n: int
    is_initial_sample: bool


class WorkSaturationInsightSchema(BaseModel):
    under_or_eq_4h_avg_delta: float | None = None
    under_or_eq_4h_days: int = 0
    over_4h_avg_delta: float | None = None
    over_4h_days: int = 0


class CognitiveDebtByAiModeSchema(BaseModel):
    ai_design_mode: AiDesignMode
    n_sessions: int
    avg_debt_score: float
    extraccion_pct: float
    reconocimiento_pct: float
    copia_pasiva_pct: float
    intention_gap_rate_pct: float
    delayed_retention_rate_pct: float | None = None


class CognitiveDebtSummarySchema(BaseModel):
    n_evaluated: int = 0
    overall_avg_debt_score: float | None = None
    overall_gap_rate_pct: float | None = None
    by_ai_design_mode: list[CognitiveDebtByAiModeSchema] = Field(default_factory=list)


class CognitiveDebtHighlightSchema(BaseModel):
    overall_avg_debt_score: float
    overall_gap_rate_pct: float
    n_evaluated: int
    is_initial_sample: bool
    highest_gap_mode: AiDesignMode | None = None
    highest_gap_rate_pct: float | None = None
    best_extraction_mode: AiDesignMode | None = None
    best_extraction_pct: float | None = None


class AnalyticsInsightsSchema(BaseModel):
    optimal_review_candidates: list[OptimalReviewTopicSchema] = Field(default_factory=list)
    fluency_gap_highlight: FluencyGapHighlightSchema | None = None
    circadian_peak: HeatmapCellSchema | None = None
    ai_latest_week: AiLatestWeekInsightSchema | None = None
    layers_latest_week: LayersLatestWeekInsightSchema | None = None
    work_fragmentation_summary: WorkFragmentationInsightSchema | None = None
    work_saturation_summary: WorkSaturationInsightSchema | None = None
    cognitive_debt_highlight: CognitiveDebtHighlightSchema | None = None


class TodayPulseSchema(BaseModel):
    date: date
    sessions_count: int = 0
    sustained_cycles_count: int = 0
    net_minutes: int = 0
    longest_focus_streak_minutes: int | None = None
    continuity_bonuses_used: int = 0
    continuity_bonuses_cap: int = DAILY_CONTINUITY_BONUS_CAP


class ConcentrationBandSchema(BaseModel):
    band_label: str
    first_distraction_count: int = 0
    first_break_count: int = 0
    first_distraction_pct: float = 0.0
    first_break_pct: float = 0.0


class FocusEfficiencyItemSchema(BaseModel):
    label: str
    subject_id: int | None = None
    avg_focus_efficiency_pct: float
    avg_net_minutes: float
    avg_break_minutes: float
    avg_paused_minutes: float
    session_count: int


class BreakPatternOutcomeSchema(BaseModel):
    pattern_key: str
    label: str
    session_count: int
    avg_net_minutes: float
    avg_energy_delta: float | None = None
    fluida_pct: float
    avg_focus_efficiency_pct: float | None = None


class FocusAnalyticsInsightSchema(BaseModel):
    peak_distraction_band: str | None = None
    peak_distraction_count: int = 0
    peak_break_band: str | None = None
    peak_break_count: int = 0
    avg_longest_streak_minutes: float | None = None
    clean_sessions_count: int = 0
    best_efficiency_slot: str | None = None
    best_efficiency_slot_pct: float | None = None
    overall_focus_efficiency_pct: float | None = None
    best_pattern_label: str | None = None
    best_pattern_energy_delta: float | None = None
    best_pattern_fluida_pct: float | None = None


class FocusAnalyticsSchema(BaseModel):
    global_timed_sessions_count: int = 0
    min_sessions_required: int = FOCUS_ANALYTICS_MIN_SESSIONS
    unlocked: bool = False
    filtered_timed_sessions_count: int = 0
    timeline_sessions_count: int = 0
    concentration_bands: list[ConcentrationBandSchema] = Field(default_factory=list)
    efficiency_by_time_slot: list[FocusEfficiencyItemSchema] = Field(default_factory=list)
    efficiency_by_subject: list[FocusEfficiencyItemSchema] = Field(default_factory=list)
    break_pattern_comparison: list[BreakPatternOutcomeSchema] = Field(default_factory=list)
    insight: FocusAnalyticsInsightSchema = Field(default_factory=FocusAnalyticsInsightSchema)


class AnalyticsSummaryResponse(BaseModel):
    kpis: AnalyticsKpisSchema
    today_pulse: TodayPulseSchema
    heatmap_time_energy: list[HeatmapCellSchema]
    optimal_review_map: list[OptimalReviewTopicSchema]
    fluency_vs_retention_by_method: list[FluencyVsRetentionItemSchema]
    ai_agency_by_subject: list[AiAgencyBreakdownSchema]
    ai_agency_weekly: list[AiAgencyBreakdownSchema]
    progress_accumulation_weekly: list[WeeklyProgressLayerSchema]
    sequence_and_medium_summary: SequenceAndMediumSummarySchema
    work_fragmentation_impact: list[WorkFragmentationBucketSchema] = Field(default_factory=list)
    work_daily_saturation: list[WorkDailySaturationPointSchema] = Field(default_factory=list)
    work_activity_breakdown: list[WorkActivitySummarySchema] = Field(default_factory=list)
    cognitive_debt_summary: CognitiveDebtSummarySchema = Field(
        default_factory=CognitiveDebtSummarySchema
    )
    focus_analytics: FocusAnalyticsSchema = Field(default_factory=FocusAnalyticsSchema)
    insights: AnalyticsInsightsSchema = Field(default_factory=AnalyticsInsightsSchema)


# ---------------------------------------------------------------------------
# Gamificación Ética y Economía RPG (HU-010, v2.0)
# ---------------------------------------------------------------------------


class UnlockedAchievementBrief(BaseModel):
    code: str
    name: str
    icon_emoji: str
    reward_gems: int = 0
    reward_title_name: str | None = None


class SessionGamificationDeltaSchema(BaseModel):
    coins_delta: int = 0
    gems_delta: int = 0
    newly_unlocked_achievements: list[UnlockedAchievementBrief] = Field(default_factory=list)


class WalletBalanceSchema(BaseModel):
    currency_code: str
    balance: int
    lifetime_earned: int


class BranchProgressSchema(BaseModel):
    mode: str
    total_xp: int
    total_minutes: int
    session_count: int
    level: int
    current_level_xp: int
    xp_for_next_level: int
    xp_into_level: int
    progress_pct: float


class ConsistencyHeatmapDaySchema(BaseModel):
    day: date
    minutes: int
    sessions_count: int
    intensity: int


class ConsistencyOverviewSchema(BaseModel):
    weekly_days_goal: int
    active_days_this_week: int
    goal_met_this_week: bool
    rolling_14d_active_days: int
    rolling_14d_total_days: int
    qualifying_iso_weeks_count: int
    heatmap_28d: list[ConsistencyHeatmapDaySchema] = Field(default_factory=list)


class EquippedCosmeticSchema(BaseModel):
    code: str
    name: str
    category: CosmeticCategory
    icon_emoji: str | None = None
    payload_json: dict[str, Any] = Field(default_factory=dict)


class ProfileSummaryResponse(BaseModel):
    display_name: str
    weekly_days_goal: int
    minimal_mode: bool
    active_ui_theme_code: str
    active_emblem_code: str
    active_title_code: str | None = None
    equipped_theme: EquippedCosmeticSchema | None = None
    equipped_emblem: EquippedCosmeticSchema | None = None
    equipped_title: EquippedCosmeticSchema | None = None
    wallets: dict[str, WalletBalanceSchema] = Field(default_factory=dict)
    coins_balance: int = 0
    gems_balance: int = 0
    global_progress: BranchProgressSchema
    study_progress: BranchProgressSchema
    work_progress: BranchProgressSchema
    consistency: ConsistencyOverviewSchema
    achievements_unlocked: int = 0
    achievements_total: int = 0


class ProfileUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=1, max_length=80)
    weekly_days_goal: int | None = Field(default=None, ge=1, le=7)
    minimal_mode: bool | None = None

    @field_validator("display_name")
    @classmethod
    def validate_display_name(cls, value: str | None) -> str | None:
        return _validate_non_empty_name(value) if value is not None else None


class AchievementItemResponse(BaseModel):
    code: str
    name: str
    description: str
    branch: AchievementBranch
    icon_emoji: str
    current_value: int
    target_value: int
    unit_label: str
    progress_pct: float
    unlocked: bool
    unlocked_at: datetime | None = None
    reward_gems: int = 0
    reward_coins: int = 0
    reward_title_code: str | None = None
    reward_title_name: str | None = None


class ShopItemResponse(BaseModel):
    code: str
    name: str
    description: str
    category: CosmeticCategory
    rarity: ItemRarity
    currency_code: CurrencyCode | None = None
    price: int | None = None
    unlock_source: UnlockSource
    icon_emoji: str | None = None
    payload_json: dict[str, Any] = Field(default_factory=dict)
    owned: bool = False
    equipped: bool = False
    is_shiny: bool = False
    can_afford: bool = False


class ShopCatalogResponse(BaseModel):
    coins_balance: int
    gems_balance: int
    items: list[ShopItemResponse] = Field(default_factory=list)


class WalletLedgerEntryResponse(BaseModel):
    id: int
    currency_code: str
    delta: int
    balance_after: int
    source_type: LedgerSourceType
    reference_key: str
    metadata_json: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime


SessionResponse.model_rebuild()
