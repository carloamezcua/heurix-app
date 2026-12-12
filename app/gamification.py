"""Motor puro de Gamificación Ética y Economía RPG de Heurix (HU-010, v2.0).

Reglas de arquitectura e invariantes:
- Este módulo utiliza únicamente la librería estándar de Python y funciones puras
  de `app.domain` (cero imports de FastAPI o SQLAlchemy).
- Todas las funciones son puras y deterministas (sin I/O ni estado global mutable).
- Candado Anti-Trampa (Honestidad Protegida): las funciones de economía y monedas
  no aceptan `ai_delegation_level`, `perceived_effort` ni `delayed_recall_check`
  como penalizadores; ningún cálculo castiga la honestidad ni incentiva fraccionar
  bloques de tiempo.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from enum import Enum
import math

from app.domain import calculate_level_progress

# ---------------------------------------------------------------------------
# Constantes calibradas de economía y ritmo sostenible (v2.0 MVP)
# ---------------------------------------------------------------------------

DAILY_LINEAR_COIN_MINUTES: int = 240  # 4.0 h/día a tasa base lineal
COINS_PER_MINUTE_BASE: float = 0.4  # 10 monedas cada 25 min -> 96 monedas a las 4 h
DAILY_BASE_COINS_AT_THRESHOLD: float = DAILY_LINEAR_COIN_MINUTES * COINS_PER_MINUTE_BASE  # 96.0
DAMPING_SLOPE_PER_HOUR: float = 0.5  # Phi(H) = 1 / (1 + 0.5 * (H - 4))
DAMPING_INTEGRAL_COEFF: float = (COINS_PER_MINUTE_BASE * 60.0) / DAMPING_SLOPE_PER_HOUR  # 48.0

DEFAULT_WEEKLY_DAYS_GOAL: int = 4
MIN_WEEKLY_DAYS_GOAL: int = 1
MAX_WEEKLY_DAYS_GOAL: int = 7

LEVEL_MILESTONE_STEP: int = 5
LEVEL_MILESTONE_GEMS: int = 10
WEEKLY_GOAL_GEMS: int = 5

CONSISTENCY_WINDOW_DAYS: int = 14
HEATMAP_DAYS: int = 28


# ---------------------------------------------------------------------------
# Catálogos controlados (enums extensibles a v2.1+)
# ---------------------------------------------------------------------------


class CurrencyCode(str, Enum):
    COINS = "coins"
    GEMS = "gems"


class CosmeticCategory(str, Enum):
    UI_THEME = "ui_theme"
    TITLE = "title"
    EMOJI_BADGE = "emoji_badge"
    # Categorías reservadas para v2.1+ (sin migración destructiva)
    CHART_PALETTE = "chart_palette"
    POMODORO_SOUND = "pomodoro_sound"
    HAT = "hat"
    OUTFIT = "outfit"
    ACCESSORY = "accessory"
    DESK_PET = "desk_pet"
    FRAME = "frame"


class ItemRarity(str, Enum):
    COMUN = "comun"
    RARO = "raro"
    EPICO = "epico"
    LEGENDARIO = "legendario"


class UnlockSource(str, Enum):
    DEFAULT = "default"
    SHOP = "shop"
    ACHIEVEMENT = "achievement"
    CHEST_V21 = "chest_v21"


class AchievementBranch(str, Enum):
    STUDY = "study"
    WORK = "work"
    RARE = "rare"


class LedgerSourceType(str, Enum):
    SESSION_DAILY = "session_daily"
    ACHIEVEMENT = "achievement"
    WEEKLY_GOAL = "weekly_goal"
    LEVEL_MILESTONE = "level_milestone"
    SHOP_PURCHASE = "shop_purchase"
    ADJUSTMENT = "adjustment"


# ---------------------------------------------------------------------------
# Estructuras de datos inmutables
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class BranchProgress:
    """Progreso RPG de una rama (global, study o work) sobre la curva 100 * L^1.45."""

    mode: str
    total_xp: int
    total_minutes: int
    session_count: int
    level: int
    current_level_xp: int
    xp_for_next_level: int
    xp_into_level: int
    progress_pct: float


@dataclass(frozen=True, slots=True)
class ConsistencyHeatmapDay:
    """Celda diaria para el mapa de calor de consistencia sostenible (28 días)."""

    day: date
    minutes: int
    sessions_count: int
    intensity: int  # 0..4


@dataclass(frozen=True, slots=True)
class ConsistencySnapshot:
    """Resumen no punitivo de constancia semanal, ventana móvil 14d y heatmap 28d."""

    weekly_days_goal: int
    active_days_this_week: int
    goal_met_this_week: bool
    rolling_14d_active_days: int
    rolling_14d_total_days: int
    qualifying_iso_weeks: tuple[str, ...]
    heatmap_28d: tuple[ConsistencyHeatmapDay, ...]


@dataclass(frozen=True, slots=True)
class AchievementMetricsSnapshot:
    """Conteos objetivos agregados desde sesiones para evaluar los 12 logros duales.

    Nota ética (Honestidad Protegida): ninguno de estos contadores penaliza IA Nv. 3,
    energía baja, olvido ni bloqueos; `productive_failure_topics` y
    `work_stuck_ready_to_resume_sessions` premian explícitamente la honestidad.
    """

    # Rama Estudio (5)
    study_pomodoro_to_flow_sessions: int = 0
    cross_subject_transfers: int = 0
    paper_successful_recall_sessions: int = 0
    optimal_window_sessions: int = 0
    productive_failure_topics: int = 0
    # Rama Trabajo (5)
    work_deep_uninterrupted_blocks: int = 0
    work_design_or_coding_minutes: int = 0
    work_testing_or_debug_sessions: int = 0
    work_post_energy_logged_sessions: int = 0
    work_stuck_ready_to_resume_sessions: int = 0
    # Hitos Raros Transversales (2)
    total_study_minutes: int = 0
    total_work_minutes: int = 0
    qualifying_iso_weeks_count: int = 0

    @property
    def dual_balanced_minutes(self) -> int:
        """Minutos equilibrados entre ambos modos (min(estudio, trabajo))."""
        return min(max(0, self.total_study_minutes), max(0, self.total_work_minutes))


@dataclass(frozen=True, slots=True)
class AchievementRule:
    """Regla declarativa que enlaza un código de logro con su métrica y meta."""

    code: str
    metric_key: str
    target_value: int


@dataclass(frozen=True, slots=True)
class AchievementEvaluation:
    """Resultado determinista de evaluar un logro contra un snapshot de métricas."""

    code: str
    current_value: int
    target_value: int
    unlocked: bool
    progress_pct: float


ACHIEVEMENT_METRIC_KEYS: Mapping[str, str] = {
    # Estudio
    "arquitecto_esquemas": "study_pomodoro_to_flow_sessions",
    "puente_conceptual": "cross_subject_transfers",
    "mente_en_papel": "paper_successful_recall_sessions",
    "rescatista_olvido": "optimal_window_sessions",
    "fracaso_productivo": "productive_failure_topics",
    # Trabajo
    "flujo_ininterrumpido": "work_deep_uninterrupted_blocks",
    "forjador_sistemas": "work_design_or_coding_minutes",
    "codigo_auditado": "work_testing_or_debug_sessions",
    "pulso_consciente": "work_post_energy_logged_sessions",
    "navegante_niebla": "work_stuck_ready_to_resume_sessions",
    # Hitos Raros Transversales
    "mente_dual": "dual_balanced_minutes",
    "ritmo_sostenible": "qualifying_iso_weeks_count",
}


# ---------------------------------------------------------------------------
# Economía continua anti-farming (0 s extra en captura)
# ---------------------------------------------------------------------------


def calculate_daily_coins_total(total_daily_minutes: int) -> int:
    """Calcula el total determinista de monedas acumulables en un día calendario.

    - De 0 a 240 min (4.0 h): tasa lineal de 0.4 monedas/min (96 monedas a las 4 h).
    - Por encima de 240 min: integral continua de Phi(H) = 1 / (1 + 0.5 * (H - 4)):
      C(m) = 96 + 48 * ln(1 + 0.5 * (m - 240) / 60).
    - Nunca cae a cero ni bloquea sesiones largas (p. ej. jornadas de Trabajo de 6-8 h),
      y es 100 % invariante a dividir una sesión en bloques más pequeños.
    """
    if total_daily_minutes < 0:
        raise ValueError("total_daily_minutes debe ser >= 0.")
    if total_daily_minutes == 0:
        return 0
    if total_daily_minutes <= DAILY_LINEAR_COIN_MINUTES:
        return round(COINS_PER_MINUTE_BASE * total_daily_minutes)

    excess_hours = (total_daily_minutes - DAILY_LINEAR_COIN_MINUTES) / 60.0
    total = DAILY_BASE_COINS_AT_THRESHOLD + DAMPING_INTEGRAL_COEFF * math.log(
        1.0 + DAMPING_SLOPE_PER_HOUR * excess_hours
    )
    return round(total)


def calculate_daily_coin_adjustment(
    total_daily_minutes: int,
    already_recorded_coins: int,
) -> int:
    """Devuelve el delta exacto necesario para alinear el ledger diario con C(M_día)."""
    expected = calculate_daily_coins_total(total_daily_minutes)
    return expected - already_recorded_coins


def calculate_safe_wallet_delta(current_balance: int, requested_delta: int) -> tuple[int, int]:
    """Aplica un cambio de saldo garantizando piso 0 (nunca deuda punitiva).

    Devuelve `(effective_delta, new_balance)`.
    """
    if current_balance < 0:
        raise ValueError("current_balance debe ser >= 0.")
    if requested_delta >= 0:
        return requested_delta, current_balance + requested_delta

    effective_delta = max(-current_balance, requested_delta)
    return effective_delta, current_balance + effective_delta


# ---------------------------------------------------------------------------
# Progresión RPG dual (Global + Estudio + Trabajo) e hitos de nivel
# ---------------------------------------------------------------------------


def build_branch_progress(
    mode: str,
    total_xp: int,
    total_minutes: int,
    session_count: int,
) -> BranchProgress:
    """Construye el nivel y progreso porcentual de una rama RPG usando 100 * L^1.45."""
    if total_xp < 0:
        raise ValueError("total_xp debe ser >= 0.")
    if total_minutes < 0:
        raise ValueError("total_minutes debe ser >= 0.")
    if session_count < 0:
        raise ValueError("session_count debe ser >= 0.")

    progress = calculate_level_progress(total_xp)
    return BranchProgress(
        mode=mode,
        total_xp=total_xp,
        total_minutes=total_minutes,
        session_count=session_count,
        level=int(progress["level"]),
        current_level_xp=int(progress["current_level_xp"]),
        xp_for_next_level=int(progress["xp_for_next_level"]),
        xp_into_level=int(progress["xp_into_level"]),
        progress_pct=float(progress["progress_pct"]),
    )


def compute_level_milestones_reached(level: int) -> list[int]:
    """Devuelve todos los niveles múltiplos de 5 alcanzados (5, 10, 15, ...)."""
    if level < 1:
        raise ValueError("level debe ser >= 1.")
    return list(range(LEVEL_MILESTONE_STEP, level + 1, LEVEL_MILESTONE_STEP))


# ---------------------------------------------------------------------------
# Ritmo sostenible (sin rachas punitivas)
# ---------------------------------------------------------------------------


def iso_week_key(day: date) -> str:
    """Formatea una fecha en su semana ISO estable `YYYY-Www`."""
    iso_year, iso_week, _ = day.isocalendar()
    return f"{iso_year}-W{iso_week:02d}"


def _heatmap_intensity(minutes: int) -> int:
    if minutes <= 0:
        return 0
    if minutes < 45:
        return 1
    if minutes < 120:
        return 2
    if minutes < 240:
        return 3
    return 4


def evaluate_consistency(
    daily_activity: Mapping[date, tuple[int, int]],
    weekly_days_goal: int,
    reference_date: date,
) -> ConsistencySnapshot:
    """Evalúa constancia semanal flexible, ventana móvil 14d y mapa de calor 28d.

    `daily_activity` mapea cada fecha a `(total_minutes, sessions_count)`.
    """
    if not (MIN_WEEKLY_DAYS_GOAL <= weekly_days_goal <= MAX_WEEKLY_DAYS_GOAL):
        raise ValueError(
            f"weekly_days_goal debe estar entre {MIN_WEEKLY_DAYS_GOAL} y {MAX_WEEKLY_DAYS_GOAL}."
        )

    active_days_by_week: dict[str, set[date]] = defaultdict(set)
    for day, (minutes, sessions_count) in daily_activity.items():
        if minutes > 0 or sessions_count > 0:
            active_days_by_week[iso_week_key(day)].add(day)

    current_week = iso_week_key(reference_date)
    active_days_this_week = len(active_days_by_week.get(current_week, set()))
    goal_met_this_week = active_days_this_week >= weekly_days_goal

    qualifying_iso_weeks = tuple(
        sorted(
            week_label
            for week_label, days in active_days_by_week.items()
            if len(days) >= weekly_days_goal
        )
    )

    window_start = reference_date - timedelta(days=CONSISTENCY_WINDOW_DAYS - 1)
    rolling_14d_active_days = sum(
        1
        for offset in range(CONSISTENCY_WINDOW_DAYS)
        if _is_active_day(daily_activity.get(window_start + timedelta(days=offset)))
    )

    heatmap_start = reference_date - timedelta(days=HEATMAP_DAYS - 1)
    heatmap_days: list[ConsistencyHeatmapDay] = []
    for offset in range(HEATMAP_DAYS):
        current_day = heatmap_start + timedelta(days=offset)
        minutes, sessions_count = daily_activity.get(current_day, (0, 0))
        heatmap_days.append(
            ConsistencyHeatmapDay(
                day=current_day,
                minutes=max(0, minutes),
                sessions_count=max(0, sessions_count),
                intensity=_heatmap_intensity(max(0, minutes)),
            )
        )

    return ConsistencySnapshot(
        weekly_days_goal=weekly_days_goal,
        active_days_this_week=active_days_this_week,
        goal_met_this_week=goal_met_this_week,
        rolling_14d_active_days=rolling_14d_active_days,
        rolling_14d_total_days=CONSISTENCY_WINDOW_DAYS,
        qualifying_iso_weeks=qualifying_iso_weeks,
        heatmap_28d=tuple(heatmap_days),
    )


def _is_active_day(entry: tuple[int, int] | None) -> bool:
    if entry is None:
        return False
    minutes, sessions_count = entry
    return minutes > 0 or sessions_count > 0


# ---------------------------------------------------------------------------
# Evaluador determinista de los 12 logros duales
# ---------------------------------------------------------------------------


def evaluate_achievements(
    snapshot: AchievementMetricsSnapshot,
    rules: Sequence[AchievementRule],
) -> list[AchievementEvaluation]:
    """Evalúa cada regla de logro contra el snapshot objetivo de métricas."""
    results: list[AchievementEvaluation] = []
    for rule in rules:
        if rule.target_value <= 0:
            raise ValueError(f"target_value debe ser > 0 para el logro '{rule.code}'.")
        if not hasattr(snapshot, rule.metric_key):
            raise ValueError(
                f"Métrica desconocida '{rule.metric_key}' para el logro '{rule.code}'."
            )
        raw_value = int(getattr(snapshot, rule.metric_key))
        current_value = max(0, raw_value)
        unlocked = current_value >= rule.target_value
        progress_pct = round(min(100.0, (current_value / rule.target_value) * 100.0), 1)
        results.append(
            AchievementEvaluation(
                code=rule.code,
                current_value=current_value,
                target_value=rule.target_value,
                unlocked=unlocked,
                progress_pct=progress_pct,
            )
        )
    return results
