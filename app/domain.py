"""Capa de dominio pura de Heurix (Estudio + Trabajo intelectual).

Contiene catálogos controlados, cálculos de duración y ritmo circadiano,
modelo DSR simplificado de memoria, clasificadores conductuales (estudio y
trabajo profundo/fragmentado) y motor matemático de Doble XP y progresión.

Regla de arquitectura: este módulo utiliza únicamente la librería estándar
de Python y todas sus funciones son puras y deterministas.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, time
from enum import Enum
import math
import re
import unicodedata

BLOCK_MINUTES: float = 25.0
DAILY_AVATAR_XP_MAX_MINUTES: int = 250
TRANSFER_MASTERY_XP_BONUS: int = 40
AVATAR_TRANSFER_XP_PER_TOPIC: int = 25
MIN_STABILITY_DAYS: float = 1.0
MIN_DIFFICULTY: float = 0.10
MAX_DIFFICULTY: float = 0.95
DEFAULT_DIFFICULTY: float = 0.50
OPTIMAL_R_MIN: float = 0.65
OPTIMAL_R_MAX: float = 0.90


class TrackingMode(str, Enum):
    STUDY = "study"
    WORK = "work"


class SubjectContext(str, Enum):
    ESCUELA = "Escuela"
    CERTIFICACION = "Certificación"
    PROYECTO_PERSONAL = "Proyecto Personal"
    TRABAJO = "Trabajo"
    INTERES_LIBRE = "Interés Libre"


class TimerMode(str, Enum):
    POMODORO = "pomodoro"
    POMODORO_TO_FLOW = "pomodoro_to_flow"
    FREE_STOPWATCH = "free_stopwatch"


class DelayedRecallCheck(str, Enum):
    GOOD = "good"
    EFFORTFUL_OK = "effortful_ok"
    FORGOT = "forgot"


class ActivityType(str, Enum):
    RECUPERACION_ACTIVA = "recuperacion_activa"
    GENERATIVA_ELABORATIVA = "generativa_elaborativa"
    EJEMPLOS_RESUELTOS = "ejemplos_resueltos"
    EJECUCION_CONSTRUCCION = "ejecucion_construccion"
    PASIVA = "pasiva"


class WorkActivityType(str, Enum):
    DISENO_PLANEACION = "diseno_planeacion"
    PROGRAMACION = "programacion"
    DEPURACION_BUGFIX = "depuracion_bugfix"
    PRUEBAS_REVISION = "pruebas_revision"
    INVESTIGACION = "investigacion"
    DOCUMENTACION = "documentacion"
    GESTION_OTROS = "gestion_otros"


class WorkBlockType(str, Enum):
    PROFUNDO = "profundo"
    FRAGMENTADO = "fragmentado"
    SUPERFICIAL = "superficial"


class StudyMedium(str, Enum):
    PAPER_AND_SCREEN = "paper_and_screen"
    SCREEN_ONLY = "screen_only"


class PerceivedEffort(str, Enum):
    FLUIDA = "fluida"
    RETADORA = "retadora"
    PESADA = "pesada"
    ME_ATORE = "me_atore"


class DailySequenceType(str, Enum):
    BLOCKED = "blocked"
    INTERLEAVED_RELATED = "interleaved_related"
    INTERLEAVED_CROSS_SUBJECT = "interleaved_cross_subject"


class ProgressLayer(str, Enum):
    CONSOLIDADO_GENERATIVO = "consolidado_generativo"
    CONSTRUCCION_ANDAMIAJE = "construccion_andamiaje"
    PASIVO_DELEGADO = "pasivo_delegado"
    TRABAJO_PROFUNDO = "trabajo_profundo"
    TRABAJO_FRAGMENTADO = "trabajo_fragmentado"


class MasteryTier(str, Enum):
    SIN_INICIAR = "Sin_Iniciar"
    BRONCE = "Bronce"
    PLATA = "Plata"
    ORO = "Oro"
    CRISTAL = "Cristal"


class AiDesignMode(str, Enum):
    SIN_IA = "sin_ia"
    TUTOR_ANDAMIAJE = "tutor_andamiaje"
    CO_DISENADOR = "co_disenador"
    EVALUADOR_SOCRATICO = "evaluador_socratico"
    GENERACION_AUTOMATICA = "generacion_automatica"


class ProcessingModality(str, Enum):
    EXTRACCION_ESFORZADA = "extraccion_esforzada"
    RECONOCIMIENTO_FLUIDO = "reconocimiento_fluido"
    COPIA_PASIVA = "copia_pasiva"


class CognitiveDebtRisk(str, Enum):
    BAJA = "baja"
    MODERADA = "moderada"
    ALTA = "alta"


@dataclass(frozen=True, slots=True)
class CognitiveDebtAssessment:
    score: int
    risk: CognitiveDebtRisk
    intention_processing_gap: bool


@dataclass(frozen=True, slots=True)
class TopicMemoryState:
    stability_days: float
    difficulty: float


@dataclass(frozen=True, slots=True)
class SessionXpResult:
    avatar_xp_earned: int
    mastery_xp_earned: int


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


# ---------------------------------------------------------------------------
# Tiempo y ritmo circadiano
# ---------------------------------------------------------------------------


def calculate_duration_minutes(start_time: time, end_time: time) -> int:
    """Calcula la duración neta en minutos, soportando cruce de medianoche."""
    start_minutes = start_time.hour * 60 + start_time.minute
    end_minutes = end_time.hour * 60 + end_time.minute

    if end_minutes == start_minutes:
        raise ValueError("La duración de la sesión debe ser mayor a 0 minutos.")

    if end_minutes < start_minutes:
        end_minutes += 1440

    return end_minutes - start_minutes


def calculate_focus_efficiency_pct(
    duration_minutes: int,
    break_minutes: int | None,
    paused_minutes: int | None,
) -> float | None:
    """Calcula el ratio de foco neto (%) cuando existen pausas o descansos medidos.

    Devuelve `None` si ambos campos son `None` (sesiones históricas o manuales sin
    medición de pausas) para evitar fabricar falsos 100 %.
    """
    if duration_minutes <= 0:
        raise ValueError("duration_minutes debe ser mayor a 0.")
    if break_minutes is not None and break_minutes < 0:
        raise ValueError("break_minutes debe ser >= 0.")
    if paused_minutes is not None and paused_minutes < 0:
        raise ValueError("paused_minutes debe ser >= 0.")
    if break_minutes is None and paused_minutes is None:
        return None

    total_minutes = duration_minutes + (break_minutes or 0) + (paused_minutes or 0)
    return round((duration_minutes / total_minutes) * 100.0, 1)


def determine_time_slot(start_time: time) -> str:
    """Clasifica la hora de inicio en una de las 4 franjas circadianas."""
    hour = start_time.hour
    if hour < 6:
        return "Madrugada"
    if hour < 12:
        return "Mañana"
    if hour < 18:
        return "Tarde"
    return "Noche"


# ---------------------------------------------------------------------------
# Modelo DSR simplificado de memoria
# ---------------------------------------------------------------------------


def calculate_retrievability(days_since_last_touch: float, stability_days: float) -> float:
    """Calcula la accesibilidad estimada R(Δt, S) = exp(-Δt / S) en (0, 1]."""
    if stability_days <= 0:
        raise ValueError("La estabilidad (stability_days) debe ser mayor a 0.")
    if days_since_last_touch <= 0:
        return 1.0
    return math.exp(-days_since_last_touch / stability_days)


def should_prompt_recall_check(
    context: SubjectContext | str,
    days_since_last_touch: float | None,
    tracking_mode: TrackingMode | str = TrackingMode.STUDY,
) -> bool:
    """Determina si se debe mostrar el micro-chequeo de evocación de 30 s."""
    if TrackingMode(tracking_mode) == TrackingMode.WORK:
        return False
    ctx = SubjectContext(context)
    return (
        ctx in (SubjectContext.ESCUELA, SubjectContext.CERTIFICACION)
        and days_since_last_touch is not None
        and days_since_last_touch >= 1.0
    )


def is_in_optimal_window(
    days_since_last_touch: float | None,
    stability_days: float,
    target_exam_date: date | None = None,
    reference_date: date | None = None,
) -> bool:
    """Evalúa si el repaso cae en la Ventana Óptima (0.65 <= R <= 0.90 o cresta Cepeda)."""
    if days_since_last_touch is None or days_since_last_touch < 1.0:
        return False

    retrievability = calculate_retrievability(days_since_last_touch, stability_days)
    if OPTIMAL_R_MIN <= retrievability <= OPTIMAL_R_MAX:
        return True

    if target_exam_date is not None and reference_date is not None:
        retention_interval = (target_exam_date - reference_date).days
        if retention_interval > 0:
            lower_bound = max(1.0, 0.10 * retention_interval)
            upper_bound = max(1.0, 0.25 * retention_interval)
            if lower_bound <= days_since_last_touch <= upper_bound:
                return True

    return False


def update_topic_memory_state(
    stability_days: float,
    difficulty: float,
    review_count: int,
    progress_layer: ProgressLayer | str,
    delayed_recall_check: DelayedRecallCheck | str | None,
    days_since_last_touch: float | None,
) -> TopicMemoryState:
    """Actualiza estabilidad (S) y dificultad (D) del tema tras una sesión."""
    if stability_days <= 0:
        raise ValueError("La estabilidad (stability_days) debe ser mayor a 0.")
    if review_count < 0:
        raise ValueError("review_count debe ser >= 0.")

    layer = ProgressLayer(progress_layer)
    recall = DelayedRecallCheck(delayed_recall_check) if delayed_recall_check is not None else None

    if review_count == 0:
        initial_stability = 1.0 if layer == ProgressLayer.PASIVO_DELEGADO else 2.0
        return TopicMemoryState(stability_days=initial_stability, difficulty=DEFAULT_DIFFICULTY)

    if recall is not None and days_since_last_touch is not None and days_since_last_touch >= 1.0:
        retrievability = calculate_retrievability(days_since_last_touch, stability_days)

        if recall == DelayedRecallCheck.EFFORTFUL_OK:
            new_s = round(stability_days * (1.80 + 0.50 * (1.0 - retrievability)), 2)
            new_d = _clamp(difficulty + 0.02, MIN_DIFFICULTY, MAX_DIFFICULTY)
        elif recall == DelayedRecallCheck.GOOD:
            new_s = round(stability_days * (1.50 + 0.30 * (1.0 - retrievability)), 2)
            new_d = _clamp(difficulty - 0.05, MIN_DIFFICULTY, MAX_DIFFICULTY)
        else:  # DelayedRecallCheck.FORGOT
            new_s = max(MIN_STABILITY_DAYS, round(stability_days * 0.45, 2))
            new_d = _clamp(difficulty + 0.10, MIN_DIFFICULTY, MAX_DIFFICULTY)

        return TopicMemoryState(stability_days=new_s, difficulty=round(new_d, 2))

    return TopicMemoryState(
        stability_days=round(stability_days, 2),
        difficulty=round(_clamp(difficulty, MIN_DIFFICULTY, MAX_DIFFICULTY), 2),
    )


def apply_transfer_boost(stability_days: float, difficulty: float) -> TopicMemoryState:
    """Aplica el salto de estabilidad por Transferencia Aplicada desde otro tema/proyecto."""
    if stability_days <= 0:
        raise ValueError("La estabilidad (stability_days) debe ser mayor a 0.")
    new_s = round(stability_days * 2.0, 2)
    new_d = round(_clamp(difficulty - 0.05, MIN_DIFFICULTY, MAX_DIFFICULTY), 2)
    return TopicMemoryState(stability_days=new_s, difficulty=new_d)


def determine_mastery_tier(
    stability_days: float,
    review_count: int,
    mastery_xp: int,
) -> MasteryTier:
    """Asigna la insignia viva del tema según su estabilidad consolidada."""
    if review_count == 0 and mastery_xp == 0:
        return MasteryTier.SIN_INICIAR
    if stability_days < 7.0:
        return MasteryTier.BRONCE
    if stability_days < 21.0:
        return MasteryTier.PLATA
    if stability_days < 60.0:
        return MasteryTier.ORO
    return MasteryTier.CRISTAL


# ---------------------------------------------------------------------------
# Clasificadores conductuales
# ---------------------------------------------------------------------------


def classify_daily_sequence(
    day_entries: Sequence[tuple[int, int | None]],
    current_subject_id: int,
    current_topic_id: int | None,
) -> DailySequenceType:
    """Detecta automáticamente si el día fue bloqueado o entrelazado."""
    all_entries = [*day_entries, (current_subject_id, current_topic_id)]

    same_subject_topics = {
        topic_id
        for subject_id, topic_id in all_entries
        if subject_id == current_subject_id and topic_id is not None
    }
    if len(same_subject_topics) >= 2:
        return DailySequenceType.INTERLEAVED_RELATED

    distinct_subjects = {subject_id for subject_id, _ in all_entries}
    if len(distinct_subjects) >= 2:
        return DailySequenceType.INTERLEAVED_CROSS_SUBJECT

    return DailySequenceType.BLOCKED


def classify_progress_layer(
    activities: Sequence[ActivityType | str],
    ai_delegation_level: int,
) -> ProgressLayer:
    """Clasifica la sesión en su capa de progreso cognitivo."""
    if not activities:
        raise ValueError("Debe especificarse al menos una actividad.")
    if ai_delegation_level not in (0, 1, 2, 3):
        raise ValueError("ai_delegation_level debe estar entre 0 y 3.")

    activity_set = {ActivityType(activity) for activity in activities}

    if ai_delegation_level == 3 or activity_set == {ActivityType.PASIVA}:
        return ProgressLayer.PASIVO_DELEGADO

    if ai_delegation_level in (0, 1) and any(
        activity in (ActivityType.RECUPERACION_ACTIVA, ActivityType.GENERATIVA_ELABORATIVA)
        for activity in activity_set
    ):
        return ProgressLayer.CONSOLIDADO_GENERATIVO

    return ProgressLayer.CONSTRUCCION_ANDAMIAJE


def suggest_work_block_type(
    interruptions_count: int,
    duration_minutes: int,
) -> WorkBlockType:
    """Sugiere el tipo de bloque de trabajo según continuidad e interrupciones."""
    if interruptions_count < 0:
        raise ValueError("interruptions_count debe ser >= 0.")
    if duration_minutes <= 0:
        raise ValueError("duration_minutes debe ser mayor a 0.")

    if interruptions_count >= 3:
        return WorkBlockType.FRAGMENTADO
    if duration_minutes < 20:
        return WorkBlockType.SUPERFICIAL if interruptions_count == 0 else WorkBlockType.FRAGMENTADO
    if interruptions_count == 0 and duration_minutes >= 25:
        return WorkBlockType.PROFUNDO
    return WorkBlockType.FRAGMENTADO


def classify_work_progress_layer(work_block_type: WorkBlockType | str) -> ProgressLayer:
    """Mapea el tipo de bloque de trabajo a su etiqueta de capa sin mezclar con estudio."""
    block = WorkBlockType(work_block_type)
    if block == WorkBlockType.PROFUNDO:
        return ProgressLayer.TRABAJO_PROFUNDO
    return ProgressLayer.TRABAJO_FRAGMENTADO


# ---------------------------------------------------------------------------
# Deuda cognitiva y brecha Intención IA vs. Procesamiento efectivo (Estudio)
# ---------------------------------------------------------------------------

_CONSTRUCTIVE_AI_MODES = frozenset(
    {
        AiDesignMode.TUTOR_ANDAMIAJE,
        AiDesignMode.CO_DISENADOR,
        AiDesignMode.EVALUADOR_SOCRATICO,
    }
)


def evaluate_cognitive_debt(
    processing_modality: ProcessingModality | str | None,
    ai_design_mode: AiDesignMode | str | None = None,
    ai_delegation_level: int = 0,
    tracking_mode: TrackingMode | str = TrackingMode.STUDY,
) -> CognitiveDebtAssessment | None:
    """Evalúa deuda cognitiva (0-100) y brecha intención vs. procesamiento solo en Estudio.

    Regla ética (Honestidad Protegida): es un indicador puramente analítico/espejo;
    nunca reduce Avatar XP ni Mastery XP. Devuelve None si es modo Trabajo o si no
    se capturó `processing_modality` (para no fabricar datos en capturas rápidas).
    """
    if TrackingMode(tracking_mode) == TrackingMode.WORK:
        return None
    if ai_delegation_level not in (0, 1, 2, 3):
        raise ValueError("ai_delegation_level debe estar entre 0 y 3.")
    if processing_modality is None:
        return None

    modality = ProcessingModality(processing_modality)
    design_mode = AiDesignMode(ai_design_mode) if ai_design_mode is not None else None

    if modality == ProcessingModality.EXTRACCION_ESFORZADA:
        base_score = 0
    elif modality == ProcessingModality.RECONOCIMIENTO_FLUIDO:
        base_score = 45
    else:  # ProcessingModality.COPIA_PASIVA
        base_score = 85

    ai_penalty = 0
    if design_mode == AiDesignMode.GENERACION_AUTOMATICA or ai_delegation_level == 3:
        ai_penalty = 15
    elif ai_delegation_level == 2 and modality != ProcessingModality.EXTRACCION_ESFORZADA:
        ai_penalty = 10

    score = min(100, base_score + ai_penalty)
    if score <= 25:
        risk = CognitiveDebtRisk.BAJA
    elif score <= 60:
        risk = CognitiveDebtRisk.MODERADA
    else:
        risk = CognitiveDebtRisk.ALTA

    gap = (
        design_mode in _CONSTRUCTIVE_AI_MODES
        and modality != ProcessingModality.EXTRACCION_ESFORZADA
    )
    return CognitiveDebtAssessment(score=score, risk=risk, intention_processing_gap=gap)


# ---------------------------------------------------------------------------
# Motor de Doble XP y curva de niveles
# ---------------------------------------------------------------------------


def calculate_anti_cramming_factor(same_topic_daily_block_index: int) -> float:
    """Calcula el factor de rendimiento decreciente D_cram(k) para el mismo tema en un día."""
    if same_topic_daily_block_index < 1:
        raise ValueError("same_topic_daily_block_index debe ser >= 1.")
    if same_topic_daily_block_index <= 2:
        return 1.00
    if same_topic_daily_block_index == 3:
        return 0.70
    return 0.30


def calculate_session_xp(
    duration_minutes: int,
    timer_mode: TimerMode | str,
    activities: Sequence[ActivityType | str],
    medium: StudyMedium | str,
    ai_delegation_level: int,
    delayed_recall_check: DelayedRecallCheck | str | None = None,
    was_in_optimal_window: bool = False,
    daily_sequence_type: DailySequenceType | str = DailySequenceType.BLOCKED,
    same_topic_daily_block_index: int = 1,
    applied_topics_count: int = 0,
    prior_daily_minutes: int = 0,
    interleaved_bonus_already_awarded_today: bool = False,
    perceived_effort: PerceivedEffort | str | None = None,
) -> SessionXpResult:
    """Calcula XP de Avatar (con Candado Anti-Trampa) y XP de Maestría (con Anti-Cramming).

    Nota: `perceived_effort` se acepta opcionalmente por simetría con la sesión,
    pero nunca afecta ninguno de los dos cálculos (Candado Anti-Trampa).
    """
    _ = perceived_effort  # Candado Anti-Trampa: esfuerzo percibido jamás altera XP.

    if duration_minutes <= 0:
        raise ValueError("duration_minutes debe ser mayor a 0.")
    if not activities:
        raise ValueError("Debe especificarse al menos una actividad.")
    if ai_delegation_level not in (0, 1, 2, 3):
        raise ValueError("ai_delegation_level debe estar entre 0 y 3.")
    if applied_topics_count < 0:
        raise ValueError("applied_topics_count debe ser >= 0.")
    if prior_daily_minutes < 0:
        raise ValueError("prior_daily_minutes debe ser >= 0.")
    d_cram = calculate_anti_cramming_factor(same_topic_daily_block_index)

    mode = TimerMode(timer_mode)
    activity_set = {ActivityType(activity) for activity in activities}
    study_medium = StudyMedium(medium)
    recall = DelayedRecallCheck(delayed_recall_check) if delayed_recall_check is not None else None
    sequence = DailySequenceType(daily_sequence_type)

    # A. XP de Avatar (Hábito y Honestidad — nunca depende de IA ni esfuerzo percibido)
    remaining_daily_cap = max(0, DAILY_AVATAR_XP_MAX_MINUTES - prior_daily_minutes)
    effective_minutes = min(duration_minutes, remaining_daily_cap)
    effective_blocks = effective_minutes / BLOCK_MINUTES

    is_flow_bonus = mode == TimerMode.POMODORO_TO_FLOW and duration_minutes >= 40
    avatar_base = round(25 * effective_blocks)
    avatar_flow = 15 if is_flow_bonus else 0
    avatar_recall = 10 if recall is not None else 0
    avatar_window = 20 if was_in_optimal_window else 0
    avatar_interleaved = (
        15
        if (
            sequence == DailySequenceType.INTERLEAVED_RELATED
            and not interleaved_bonus_already_awarded_today
        )
        else 0
    )
    avatar_transfer = AVATAR_TRANSFER_XP_PER_TOPIC * applied_topics_count
    avatar_xp = (
        avatar_base
        + avatar_flow
        + avatar_recall
        + avatar_window
        + avatar_interleaved
        + avatar_transfer
    )

    # B. XP de Maestría (Aprendizaje Real — con Anti-Cramming)
    if ai_delegation_level == 3:
        mastery_xp = 0
    else:
        blocks = duration_minutes / BLOCK_MINUTES

        if any(
            activity in (ActivityType.RECUPERACION_ACTIVA, ActivityType.GENERATIVA_ELABORATIVA)
            for activity in activity_set
        ):
            m_activity = 1.25
        elif any(
            activity in (ActivityType.EJECUCION_CONSTRUCCION, ActivityType.EJEMPLOS_RESUELTOS)
            for activity in activity_set
        ):
            m_activity = 1.00
        else:
            m_activity = 0.20

        m_medium = 1.10 if study_medium == StudyMedium.PAPER_AND_SCREEN else 1.00
        m_ai = 1.00 if ai_delegation_level in (0, 1) else 0.60
        m_flow = 1.20 if is_flow_bonus else 1.00
        m_spacing = 1.50 if was_in_optimal_window else 1.00

        if recall == DelayedRecallCheck.EFFORTFUL_OK:
            b_m_recall = 30
        elif recall == DelayedRecallCheck.GOOD:
            b_m_recall = 20
        elif recall == DelayedRecallCheck.FORGOT:
            b_m_recall = 10
        else:
            b_m_recall = 0

        b_m_interleaved = 20 if sequence == DailySequenceType.INTERLEAVED_RELATED else 0

        mastery_base = round(
            (25 * blocks) * m_activity * m_medium * m_ai * m_flow * m_spacing * d_cram
        )
        mastery_xp = mastery_base + b_m_recall + b_m_interleaved

    return SessionXpResult(avatar_xp_earned=avatar_xp, mastery_xp_earned=mastery_xp)


def calculate_work_session_xp(
    duration_minutes: int,
    timer_mode: TimerMode | str,
    activities: Sequence[WorkActivityType | str],
    work_block_type: WorkBlockType | str,
    ai_delegation_level: int,
    applied_topics_count: int = 0,
    prior_daily_minutes: int = 0,
    perceived_effort: PerceivedEffort | str | None = None,
    interruptions_count: int = 0,
    post_energy_level: int | None = None,
) -> SessionXpResult:
    """Calcula XP ética en modo Trabajo (SDT + Honestidad Protegida).

    - `mastery_xp_earned` es siempre 0 (exclusiva de consolidación de memoria en estudio).
    - `avatar_xp_earned` respeta el tope diario saludable (~4 h = 250 min) y nunca
      penaliza `ai_delegation_level` (0..3), `perceived_effort`, `interruptions_count`
      ni drenaje en `post_energy_level`.
    """
    _ = (perceived_effort, interruptions_count, post_energy_level)

    if duration_minutes <= 0:
        raise ValueError("duration_minutes debe ser mayor a 0.")
    if not activities:
        raise ValueError("Debe especificarse al menos una actividad de trabajo.")
    if ai_delegation_level not in (0, 1, 2, 3):
        raise ValueError("ai_delegation_level debe estar entre 0 y 3.")
    if applied_topics_count < 0:
        raise ValueError("applied_topics_count debe ser >= 0.")
    if prior_daily_minutes < 0:
        raise ValueError("prior_daily_minutes debe ser >= 0.")

    mode = TimerMode(timer_mode)
    _ = {WorkActivityType(activity) for activity in activities}
    block = WorkBlockType(work_block_type)

    remaining_daily_cap = max(0, DAILY_AVATAR_XP_MAX_MINUTES - prior_daily_minutes)
    effective_minutes = min(duration_minutes, remaining_daily_cap)
    effective_blocks = effective_minutes / BLOCK_MINUTES

    avatar_base = round(25 * effective_blocks)
    is_deep_focus_bonus = effective_minutes > 0 and (
        (mode == TimerMode.POMODORO_TO_FLOW and duration_minutes >= 40)
        or (block == WorkBlockType.PROFUNDO and duration_minutes >= 40)
    )
    avatar_focus = 15 if is_deep_focus_bonus else 0
    avatar_transfer = AVATAR_TRANSFER_XP_PER_TOPIC * applied_topics_count

    avatar_xp = avatar_base + avatar_focus + avatar_transfer
    return SessionXpResult(avatar_xp_earned=avatar_xp, mastery_xp_earned=0)


def xp_required_for_level(level: int) -> int:
    """XP requerida para avanzar del nivel L al nivel L + 1: round(100 * L^1.45)."""
    if level < 1:
        raise ValueError("level debe ser >= 1.")
    return round(100 * (level**1.45))


def calculate_level_progress(total_xp: int) -> dict[str, int | float]:
    """Calcula el nivel actual y el progreso porcentual hacia el siguiente nivel."""
    xp = max(0, total_xp)
    level = 1
    current_level_xp = 0

    while True:
        xp_for_next = xp_required_for_level(level)
        if xp < current_level_xp + xp_for_next:
            break
        current_level_xp += xp_for_next
        level += 1

    xp_into_level = xp - current_level_xp
    progress_pct = round((xp_into_level / xp_for_next) * 100.0, 1)

    return {
        "level": level,
        "current_level_xp": current_level_xp,
        "xp_for_next_level": xp_for_next,
        "xp_into_level": xp_into_level,
        "progress_pct": progress_pct,
    }


# ---------------------------------------------------------------------------
# Normalización de etiquetas transversales (Personal Informatics)
# ---------------------------------------------------------------------------

_TAG_NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def normalize_tag_slug(raw: str) -> str:
    """Normaliza una etiqueta libre a slug consistente (sin acentos, minúsculas, guiones)."""
    cleaned = raw.strip().lstrip("#").strip()
    if not cleaned:
        raise ValueError("La etiqueta no puede estar vacía.")
    ascii_folded = (
        unicodedata.normalize("NFKD", cleaned).encode("ascii", "ignore").decode("ascii").lower()
    )
    slug = _TAG_NON_ALNUM_RE.sub("-", ascii_folded).strip("-")
    if not slug:
        raise ValueError("La etiqueta debe contener al menos una letra o número.")
    return slug[:50]
