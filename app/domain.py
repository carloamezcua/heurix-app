"""Capa de dominio pura de Heurix (Estudio + Trabajo intelectual).

Contiene catálogos controlados, cálculos de duración y ritmo circadiano,
modelo DSR simplificado de memoria, clasificadores conductuales (estudio y
trabajo profundo/fragmentado) y motor matemático de Doble XP y progresión.

Regla de arquitectura: este módulo utiliza únicamente la librería estándar
de Python y todas sus funciones son puras y deterministas.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, time
from enum import Enum
import math
import re
from typing import Any
import unicodedata

BLOCK_MINUTES: float = 25.0
DAILY_AVATAR_XP_MAX_MINUTES: int = 250
FLOW_MIN_MINUTES: int = 40
MIN_CYCLE_FOCUS_MINUTES: int = 20
MIN_CYCLE_BREAK_MINUTES: int = 3
MAX_CYCLE_BREAK_MINUTES: int = 15
PAUSE_STREAK_CUT_THRESHOLD_SECONDS: int = 30
CONTINUITY_AVATAR_XP_BONUS: int = 15
DAILY_CONTINUITY_BONUS_CAP: int = 4
TRANSFER_MASTERY_XP_BONUS: int = 40
AVATAR_TRANSFER_XP_PER_TOPIC: int = 25
MIN_STABILITY_DAYS: float = 1.0
MIN_DIFFICULTY: float = 0.10
MAX_DIFFICULTY: float = 0.95
DEFAULT_DIFFICULTY: float = 0.50
OPTIMAL_R_MIN: float = 0.65
OPTIMAL_R_MAX: float = 0.90
FOCUS_ANALYTICS_MIN_SESSIONS: int = 15
CONCENTRATION_MINUTE_BANDS: tuple[tuple[str, int, int | None], ...] = (
    ("0–10m", 0, 10),
    ("10–20m", 10, 20),
    ("20–30m", 20, 30),
    ("30–45m", 30, 45),
    ("45m+", 45, None),
)
BREAK_PATTERN_LABELS: dict[str, str] = {
    "chained": "Encadenados (3:1)",
    "planned_break": "Con descanso",
    "continuous": "De corrido",
    "with_distractions": "Con pausas / cortes",
}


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


class PauseEventType(str, Enum):
    BREAK = "break"
    PAUSE = "pause"
    INTERRUPTION = "interruption"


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
class PauseEvent:
    type: PauseEventType
    at_net_min: int
    duration_sec: int = 0


@dataclass(frozen=True, slots=True)
class SessionTimingInput:
    session_id: int
    start_time: time
    end_time: time
    actual_end_time: time | None
    duration_minutes: int
    timer_mode: TimerMode
    pause_events: tuple[PauseEvent, ...] | None = None
    tracking_mode: TrackingMode = TrackingMode.STUDY
    work_block_type: WorkBlockType | None = None


@dataclass(frozen=True, slots=True)
class SessionContinuityMetrics:
    longest_focus_streak_minutes: int | None
    intra_session_cycles: int
    inter_session_cycle: bool
    sustained_cycles_count: int
    has_flow_immersion: bool
    raw_continuity_bonuses: int
    continuity_bonuses_awarded: int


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


def is_timed_telemetry_session(
    break_minutes: int | None,
    paused_minutes: int | None,
    pause_events: Sequence[Any] | None,
) -> bool:
    """Indica si una sesión tiene telemetría real de cronómetro/pausas."""
    return pause_events is not None or break_minutes is not None or paused_minutes is not None


def classify_minute_band(minute: int) -> str:
    """Clasifica un minuto neto dentro de las 5 bandas de concentración extrema."""
    m = max(0, minute)
    for label, _start, end in CONCENTRATION_MINUTE_BANDS:
        if end is None or m < end:
            return label
    return CONCENTRATION_MINUTE_BANDS[-1][0]


def extract_first_block_events(
    duration_minutes: int,
    pause_events: Sequence[PauseEvent | Mapping[str, Any]] | None,
) -> tuple[int | None, int | None]:
    """Devuelve `(first_distraction_min, first_break_min)` dentro de una sesión.

    - `first_distraction_min`: menor minuto neto de un evento `interruption` o una
      `pause` de >= 30 s.
    - `first_break_min`: menor minuto neto (> 0) de un `break` planeado de >= 30 s.
    """
    events = parse_pause_events(pause_events)
    if events is None:
        return None, None

    first_distraction: int | None = None
    first_break: int | None = None
    for ev in events:
        clamped_min = max(0, min(duration_minutes, ev.at_net_min))
        if ev.type == PauseEventType.INTERRUPTION or (
            ev.type == PauseEventType.PAUSE
            and ev.duration_sec >= PAUSE_STREAK_CUT_THRESHOLD_SECONDS
        ):
            if first_distraction is None or clamped_min < first_distraction:
                first_distraction = clamped_min
        elif (
            ev.type == PauseEventType.BREAK
            and ev.duration_sec >= PAUSE_STREAK_CUT_THRESHOLD_SECONDS
            and clamped_min > 0
        ):
            if first_break is None or clamped_min < first_break:
                first_break = clamped_min

    return first_distraction, first_break


def classify_break_pattern(
    *,
    sustained_cycles_count: int,
    break_minutes: int | None,
    paused_minutes: int | None,
    pause_events: Sequence[PauseEvent | Mapping[str, Any]] | None,
    interruptions_count: int,
) -> str | None:
    """Clasifica una sesión con telemetría en uno de los 4 patrones de descanso/foco."""
    if not is_timed_telemetry_session(break_minutes, paused_minutes, pause_events):
        return None

    events = parse_pause_events(pause_events) or ()
    has_break_ev = any(
        ev.type == PauseEventType.BREAK
        and ev.duration_sec >= PAUSE_STREAK_CUT_THRESHOLD_SECONDS
        for ev in events
    )
    has_distraction_ev = any(
        ev.type == PauseEventType.INTERRUPTION
        or (
            ev.type == PauseEventType.PAUSE
            and ev.duration_sec >= PAUSE_STREAK_CUT_THRESHOLD_SECONDS
        )
        for ev in events
    )

    if sustained_cycles_count >= 2:
        return "chained"
    if (break_minutes or 0) > 0 or has_break_ev:
        return "planned_break"
    if (paused_minutes or 0) == 0 and interruptions_count == 0 and not has_distraction_ev:
        return "continuous"
    return "with_distractions"


# ---------------------------------------------------------------------------
# Línea de tiempo intra-sesión, Tramo continuo máximo y Ciclos Sostenidos 3:1
# ---------------------------------------------------------------------------


def parse_pause_events(
    raw_events: Sequence[PauseEvent | Mapping[str, Any]] | None,
) -> tuple[PauseEvent, ...] | None:
    """Normaliza y ordena eventos `pause_events`, preservando `None` en sesiones sin medición."""
    if raw_events is None:
        return None

    parsed: list[PauseEvent] = []
    for item in raw_events:
        if isinstance(item, PauseEvent):
            ev = item
        else:
            ev_type = PauseEventType(item["type"])
            at_net_min = int(item["at_net_min"])
            duration_sec = int(item.get("duration_sec", 0))
            ev = PauseEvent(type=ev_type, at_net_min=at_net_min, duration_sec=duration_sec)
        if ev.at_net_min < 0:
            raise ValueError("at_net_min debe ser >= 0.")
        if ev.duration_sec < 0:
            raise ValueError("duration_sec debe ser >= 0.")
        parsed.append(ev)

    parsed.sort(key=lambda e: e.at_net_min)
    return tuple(parsed)


def calculate_longest_focus_streak(
    duration_minutes: int,
    pause_events: Sequence[PauseEvent | Mapping[str, Any]] | None,
) -> int | None:
    """Calcula el tramo continuo máximo de foco (min) a partir de `pause_events`.

    Devuelve `None` si `pause_events` es `None` (sesiones históricas o manuales sin
    línea de tiempo) para evitar fabricar métricas artificiales. Un evento `pause` o
    `break` corta la racha cuando dura >= 30 s (umbral HU-015); una `interruption`
    explícita siempre marca un corte en `at_net_min`.
    """
    if duration_minutes <= 0:
        raise ValueError("duration_minutes debe ser mayor a 0.")

    events = parse_pause_events(pause_events)
    if events is None:
        return None
    if not events:
        return duration_minutes

    cuts: list[int] = []
    for ev in events:
        clamped_min = max(0, min(duration_minutes, ev.at_net_min))
        if ev.type == PauseEventType.INTERRUPTION or ev.duration_sec >= PAUSE_STREAK_CUT_THRESHOLD_SECONDS:
            cuts.append(clamped_min)

    if not cuts:
        return duration_minutes

    cuts.sort()
    longest = 0
    prev = 0
    for cut in cuts:
        longest = max(longest, cut - prev)
        prev = cut
    longest = max(longest, duration_minutes - prev)
    return longest


def max_sustained_break_minutes(focus_a_minutes: int) -> int:
    """Devuelve el tope proporcional `min(15, ⌊Foco A / 3⌋)` para un Ciclo Sostenido 3:1."""
    if focus_a_minutes < MIN_CYCLE_FOCUS_MINUTES:
        return 0
    return min(MAX_CYCLE_BREAK_MINUTES, focus_a_minutes // 3)


def is_valid_sustained_break_seconds(
    focus_a_minutes: int,
    break_duration_sec: int,
    focus_b_minutes: int,
) -> bool:
    """Evalúa la regla proporcional 3:1 (`Foco A -> Descanso -> Foco B`).

    - Foco A >= 20 min netos y Foco B >= 20 min netos.
    - Descanso intencional entre 3 min (180 s) y min(15 min, ⌊Foco A / 3⌋).
    """
    if focus_a_minutes < MIN_CYCLE_FOCUS_MINUTES or focus_b_minutes < MIN_CYCLE_FOCUS_MINUTES:
        return False
    if break_duration_sec < MIN_CYCLE_BREAK_MINUTES * 60:
        return False
    max_break_min = max_sustained_break_minutes(focus_a_minutes)
    return break_duration_sec <= max_break_min * 60


def _extract_session_focus_structure(
    duration_minutes: int,
    events: tuple[PauseEvent, ...] | None,
) -> tuple[list[int], list[bool], int, int]:
    """Divide una sesión en bloques de foco separados únicamente por `break` intencionales.

    Regla ética (Honestidad Protegida): las pausas por distracción (`pause`) o micro-cortes
    (`interruption`) jamás generan un Ciclo Sostenido y tampoco dividen bloques para
    penalizar el bono de continuidad.

    Devuelve `(blocks, intra_cycle_flags, leading_break_sec, trailing_break_sec)`.
    """
    if events is None:
        return [duration_minutes], [False], 0, 0

    # Agrupar `break` significativos (>= 30 s) por minuto neto para evitar fragmentar un descanso largo
    merged_breaks: list[tuple[int, int]] = []
    for ev in events:
        if ev.type != PauseEventType.BREAK or ev.duration_sec < PAUSE_STREAK_CUT_THRESHOLD_SECONDS:
            continue
        clamped_min = max(0, min(duration_minutes, ev.at_net_min))
        if merged_breaks and merged_breaks[-1][0] == clamped_min:
            prev_min, prev_sec = merged_breaks[-1]
            merged_breaks[-1] = (prev_min, prev_sec + ev.duration_sec)
        else:
            merged_breaks.append((clamped_min, ev.duration_sec))

    leading_break_sec = 0
    if merged_breaks and merged_breaks[0][0] == 0:
        _, leading_break_sec = merged_breaks.pop(0)

    trailing_break_sec = 0
    if merged_breaks and merged_breaks[-1][0] == duration_minutes:
        _, trailing_break_sec = merged_breaks.pop()

    if not merged_breaks:
        return [duration_minutes], [False], leading_break_sec, trailing_break_sec

    cuts = [0, *(minute for minute, _ in merged_breaks), duration_minutes]
    blocks = [cuts[idx + 1] - cuts[idx] for idx in range(len(cuts) - 1)]
    intra_cycle_flags = [False] * len(blocks)
    for idx, (_, break_sec) in enumerate(merged_breaks):
        if is_valid_sustained_break_seconds(blocks[idx], break_sec, blocks[idx + 1]):
            intra_cycle_flags[idx + 1] = True

    return blocks, intra_cycle_flags, leading_break_sec, trailing_break_sec


def _block_qualifies_flow(
    block_minutes: int,
    timer_mode: TimerMode,
    tracking_mode: TrackingMode,
    work_block_type: WorkBlockType | None,
    *,
    has_timeline: bool,
) -> bool:
    """Determina si un bloque de foco califica para Inmersión Continua (Flow >= 40 min)."""
    if block_minutes < FLOW_MIN_MINUTES:
        return False
    if has_timeline:
        return True
    if timer_mode in (TimerMode.POMODORO_TO_FLOW, TimerMode.FREE_STOPWATCH):
        return True
    return tracking_mode == TrackingMode.WORK and work_block_type == WorkBlockType.PROFUNDO


def analyze_day_continuity(
    day_sessions: Sequence[SessionTimingInput],
) -> dict[int, SessionContinuityMetrics]:
    """Analiza tramo continuo máximo, bloques encadenados (3:1) y bonos de continuidad de un día.

    Regla intra-sesión (HU-025):
    - Los bloques encadenados (`0, 2, 3, 4...`) cuentan cada bloque de foco (>= 20 min) enlazado
      al menos a otro bloque mediante el botón `Descanso` (`break` intencional entre 3 min y
      `min(15 min, ⌊Foco A / 3⌋)`) dentro de la misma sesión.
    - Un bloque aislado o seguido de descanso sin retorno vale `0`; las pausas por distracción
      (`pause`) y los huecos entre sesiones separadas nunca cuentan como bloques encadenados.
    - El bono de continuidad (`+15 XP` Avatar, tope diario `DAILY_CONTINUITY_BONUS_CAP = 4`)
      se dispara 1 vez por cada bloque en Flow (>= 40 min) o cada retorno válido tras Descanso
      (`P2`, `P3`...) sin doble conteo sobre el mismo bloque, preservando equidad con Flow.
    """
    ordered = sorted(day_sessions, key=lambda s: (s.start_time, s.session_id))
    results: dict[int, SessionContinuityMetrics] = {}

    prior_daily_minutes = 0
    prior_continuity_bonuses = 0

    for sess in ordered:
        events = parse_pause_events(sess.pause_events)
        longest_streak = calculate_longest_focus_streak(sess.duration_minutes, events)
        blocks, intra_cycle_flags, _, _ = _extract_session_focus_structure(
            sess.duration_minutes, events
        )

        chained_flags = [False] * len(blocks)
        for idx in range(len(blocks) - 1):
            if intra_cycle_flags[idx + 1]:
                chained_flags[idx] = True
                chained_flags[idx + 1] = True
        chained_blocks_count = sum(1 for flag in chained_flags if flag)

        has_flow = False
        raw_bonuses = 0
        for idx, block_min in enumerate(blocks):
            block_flow = _block_qualifies_flow(
                block_min,
                sess.timer_mode,
                sess.tracking_mode,
                sess.work_block_type,
                has_timeline=events is not None,
            )
            if block_flow:
                has_flow = True
            block_cycle = intra_cycle_flags[idx]
            if block_flow or block_cycle:
                raw_bonuses += 1

        remaining_cap_minutes = max(0, DAILY_AVATAR_XP_MAX_MINUTES - prior_daily_minutes)
        remaining_bonus_slots = max(0, DAILY_CONTINUITY_BONUS_CAP - prior_continuity_bonuses)
        awarded = min(raw_bonuses, remaining_bonus_slots) if remaining_cap_minutes > 0 else 0

        intra_cycles = sum(1 for flag in intra_cycle_flags if flag)

        results[sess.session_id] = SessionContinuityMetrics(
            longest_focus_streak_minutes=longest_streak,
            intra_session_cycles=intra_cycles,
            inter_session_cycle=False,
            sustained_cycles_count=chained_blocks_count,
            has_flow_immersion=has_flow,
            raw_continuity_bonuses=raw_bonuses,
            continuity_bonuses_awarded=awarded,
        )

        prior_daily_minutes += sess.duration_minutes
        prior_continuity_bonuses += awarded

    return results


def determine_time_slot(
    start_time: time,
    end_time: time | None = None,
) -> str:
    """Clasifica una sesión en una de las 4 franjas circadianas según su punto medio real.

    Cuando se recibe `end_time` (preferentemente `actual_end_time`, o `end_time` neto
    como respaldo), calcula el punto medio del intervalo `start_time -> end_time`
    soportando cruce de medianoche (p. ej. 23:58 -> 01:28 -> 00:43 -> Madrugada).
    Si `end_time` es `None`, clasifica por `start_time` por retrocompatibilidad.
    """
    if end_time is None:
        hour = start_time.hour
    else:
        start_min = start_time.hour * 60 + start_time.minute
        end_min = end_time.hour * 60 + end_time.minute
        if end_min < start_min:
            end_min += 1440
        midpoint_min = ((start_min + end_min) // 2) % 1440
        hour = midpoint_min // 60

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
    *,
    longest_focus_streak: int | None = None,
    break_minutes: int | None = None,
    paused_minutes: int | None = None,
) -> WorkBlockType:
    """Sugiere el tipo de bloque de trabajo según tramo continuo, pausas e interrupciones.

    - Bloques < 20 min: `Superficial` (0 int.) o `Fragmentado` (>= 1 int.).
    - Con `pause_events` (`longest_focus_streak` disponible): `Profundo` si
      `longest_focus_streak >= 25`, `interruptions_count <= 2` y la proporción de pausas
      involuntarias `paused_minutes / total_minutes < 0.40`.
    - Sin `pause_events` (manuales): `Profundo` si (`interruptions_count == 0` y
      `duration_minutes >= 25`) o (`interruptions_count == 1` y `duration_minutes >= 50`).
    """
    if interruptions_count < 0:
        raise ValueError("interruptions_count debe ser >= 0.")
    if duration_minutes <= 0:
        raise ValueError("duration_minutes debe ser mayor a 0.")
    if longest_focus_streak is not None and longest_focus_streak < 0:
        raise ValueError("longest_focus_streak debe ser >= 0.")
    if break_minutes is not None and break_minutes < 0:
        raise ValueError("break_minutes debe ser >= 0.")
    if paused_minutes is not None and paused_minutes < 0:
        raise ValueError("paused_minutes debe ser >= 0.")

    if duration_minutes < 20:
        return WorkBlockType.SUPERFICIAL if interruptions_count == 0 else WorkBlockType.FRAGMENTADO

    if longest_focus_streak is not None:
        paused = paused_minutes or 0
        total_minutes = duration_minutes + (break_minutes or 0) + paused
        if (
            longest_focus_streak >= 25
            and interruptions_count <= 2
            and paused * 5 < 2 * total_minutes
        ):
            return WorkBlockType.PROFUNDO
        return WorkBlockType.FRAGMENTADO

    if (interruptions_count == 0 and duration_minutes >= 25) or (
        interruptions_count == 1 and duration_minutes >= 50
    ):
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
    continuity_bonuses_count: int | None = None,
    prior_daily_continuity_bonuses: int = 0,
    has_flow_immersion: bool | None = None,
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
    if prior_daily_continuity_bonuses < 0:
        raise ValueError("prior_daily_continuity_bonuses debe ser >= 0.")
    if continuity_bonuses_count is not None and continuity_bonuses_count < 0:
        raise ValueError("continuity_bonuses_count debe ser >= 0.")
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

    is_flow_bonus = (
        has_flow_immersion
        if has_flow_immersion is not None
        else (
            mode in (TimerMode.POMODORO_TO_FLOW, TimerMode.FREE_STOPWATCH)
            and duration_minutes >= FLOW_MIN_MINUTES
        )
    )
    raw_continuity = (
        continuity_bonuses_count
        if continuity_bonuses_count is not None
        else (1 if is_flow_bonus else 0)
    )
    remaining_continuity_slots = max(0, DAILY_CONTINUITY_BONUS_CAP - prior_daily_continuity_bonuses)
    awarded_continuity = (
        min(raw_continuity, remaining_continuity_slots) if effective_minutes > 0 else 0
    )

    avatar_base = round(25 * effective_blocks)
    avatar_flow = CONTINUITY_AVATAR_XP_BONUS * awarded_continuity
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
    continuity_bonuses_count: int | None = None,
    prior_daily_continuity_bonuses: int = 0,
) -> SessionXpResult:
    """Calcula XP ética en modo Trabajo (SDT + Honestidad Protegida).

    - `mastery_xp_earned` es siempre 0 (exclusiva de consolidación de memoria en estudio).
    - `avatar_xp_earned` respeta el tope diario saludable (~4 h = 250 min) y el tope diario
      de bonos de continuidad (4/día), y nunca penaliza `ai_delegation_level` (0..3),
      `perceived_effort`, `interruptions_count` ni drenaje en `post_energy_level`.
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
    if prior_daily_continuity_bonuses < 0:
        raise ValueError("prior_daily_continuity_bonuses debe ser >= 0.")
    if continuity_bonuses_count is not None and continuity_bonuses_count < 0:
        raise ValueError("continuity_bonuses_count debe ser >= 0.")

    mode = TimerMode(timer_mode)
    _ = {WorkActivityType(activity) for activity in activities}
    block = WorkBlockType(work_block_type)

    remaining_daily_cap = max(0, DAILY_AVATAR_XP_MAX_MINUTES - prior_daily_minutes)
    effective_minutes = min(duration_minutes, remaining_daily_cap)
    effective_blocks = effective_minutes / BLOCK_MINUTES

    avatar_base = round(25 * effective_blocks)
    default_flow = duration_minutes >= FLOW_MIN_MINUTES and (
        mode in (TimerMode.POMODORO_TO_FLOW, TimerMode.FREE_STOPWATCH)
        or block == WorkBlockType.PROFUNDO
    )
    raw_continuity = (
        continuity_bonuses_count
        if continuity_bonuses_count is not None
        else (1 if default_flow else 0)
    )
    remaining_continuity_slots = max(0, DAILY_CONTINUITY_BONUS_CAP - prior_daily_continuity_bonuses)
    awarded_continuity = (
        min(raw_continuity, remaining_continuity_slots) if effective_minutes > 0 else 0
    )
    avatar_focus = CONTINUITY_AVATAR_XP_BONUS * awarded_continuity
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
