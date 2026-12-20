"""Pruebas unitarias para la capa de dominio pura (app/domain.py)."""

from datetime import date, time
import math

import pytest

from app.domain import (
    DAILY_CONTINUITY_BONUS_CAP,
    ActivityType,
    AiDesignMode,
    CognitiveDebtRisk,
    DailySequenceType,
    DelayedRecallCheck,
    MasteryTier,
    PauseEvent,
    PauseEventType,
    PerceivedEffort,
    ProcessingModality,
    ProgressLayer,
    SessionTimingInput,
    StudyMedium,
    SubjectContext,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
    analyze_day_continuity,
    apply_transfer_boost,
    calculate_anti_cramming_factor,
    calculate_duration_minutes,
    calculate_focus_efficiency_pct,
    calculate_level_progress,
    calculate_longest_focus_streak,
    calculate_retrievability,
    calculate_session_xp,
    calculate_work_session_xp,
    classify_break_pattern,
    classify_daily_sequence,
    classify_minute_band,
    classify_progress_layer,
    classify_work_progress_layer,
    determine_mastery_tier,
    determine_time_slot,
    evaluate_cognitive_debt,
    extract_first_block_events,
    is_in_optimal_window,
    is_timed_telemetry_session,
    is_valid_sustained_break_seconds,
    max_sustained_break_minutes,
    normalize_tag_slug,
    should_prompt_recall_check,
    suggest_work_block_type,
    update_topic_memory_state,
    xp_required_for_level,
)

# ---------------------------------------------------------------------------
# Duración y franjas circadianas
# ---------------------------------------------------------------------------


def test_calculate_duration_normal_and_midnight_crossing() -> None:
    assert calculate_duration_minutes(time(9, 0), time(9, 50)) == 50
    assert calculate_duration_minutes(time(23, 10), time(0, 25)) == 75
    assert calculate_duration_minutes(time(23, 59), time(0, 0)) == 1


def test_calculate_duration_rejects_zero() -> None:
    with pytest.raises(ValueError, match="mayor a 0"):
        calculate_duration_minutes(time(14, 30), time(14, 30))


def test_calculate_focus_efficiency_pct() -> None:
    # Sesiones históricas / manuales sin medición de pausas -> None (sin falsos 100%)
    assert calculate_focus_efficiency_pct(50, None, None) is None

    # Medición explícita de cero pausas -> 100.0%
    assert calculate_focus_efficiency_pct(50, 0, 0) == 100.0

    # Descansos y pausas combinados o parciales
    assert calculate_focus_efficiency_pct(50, 5, 5) == 83.3
    assert calculate_focus_efficiency_pct(45, 5, 0) == 90.0
    assert calculate_focus_efficiency_pct(30, None, 10) == 75.0

    with pytest.raises(ValueError, match="duration_minutes"):
        calculate_focus_efficiency_pct(0, 5, 0)
    with pytest.raises(ValueError, match="break_minutes"):
        calculate_focus_efficiency_pct(30, -1, 0)
    with pytest.raises(ValueError, match="paused_minutes"):
        calculate_focus_efficiency_pct(30, 0, -2)


@pytest.mark.parametrize(
    ("start", "expected_slot"),
    [
        (time(0, 0), "Madrugada"),
        (time(5, 59), "Madrugada"),
        (time(6, 0), "Mañana"),
        (time(11, 59), "Mañana"),
        (time(12, 0), "Tarde"),
        (time(17, 59), "Tarde"),
        (time(18, 0), "Noche"),
        (time(23, 59), "Noche"),
    ],
)
def test_determine_time_slot_boundaries(start: time, expected_slot: str) -> None:
    assert determine_time_slot(start) == expected_slot


@pytest.mark.parametrize(
    ("start", "end", "expected_slot"),
    [
        # Cruce de medianoche: 23:58 -> 01:28 (punto medio 00:43 -> Madrugada)
        (time(23, 58), time(1, 28), "Madrugada"),
        # Cruce de medianoche pero punto medio aún en Noche: 23:00 -> 00:30 (23:45)
        (time(23, 0), time(0, 30), "Noche"),
        # Frontera 00:00 exacta y minuto anterior
        (time(23, 30), time(0, 30), "Madrugada"),
        (time(23, 29), time(0, 29), "Noche"),
        # Frontera 06:00 exacta y minuto anterior
        (time(5, 30), time(6, 30), "Mañana"),
        (time(5, 29), time(6, 29), "Madrugada"),
        # Frontera 12:00 exacta y minuto anterior
        (time(11, 30), time(12, 30), "Tarde"),
        (time(11, 29), time(12, 29), "Mañana"),
        # Frontera 18:00 exacta y minuto anterior
        (time(17, 30), time(18, 30), "Noche"),
        (time(17, 29), time(18, 29), "Tarde"),
    ],
)
def test_determine_time_slot_midpoint_and_midnight_crossing(
    start: time,
    end: time,
    expected_slot: str,
) -> None:
    assert determine_time_slot(start, end) == expected_slot


# ---------------------------------------------------------------------------
# Modelo DSR: Accesibilidad, Micro-chequeo, Ventana Óptima y Estabilidad
# ---------------------------------------------------------------------------


def test_calculate_retrievability() -> None:
    assert calculate_retrievability(0.0, 5.0) == 1.0
    assert calculate_retrievability(-1.0, 5.0) == 1.0
    assert math.isclose(calculate_retrievability(2.0, 10.0), math.exp(-0.2), rel_tol=1e-9)

    with pytest.raises(ValueError):
        calculate_retrievability(1.0, 0.0)


@pytest.mark.parametrize(
    ("context", "delta_t", "expected"),
    [
        (SubjectContext.ESCUELA, 1.0, True),
        (SubjectContext.CERTIFICACION, 3.5, True),
        (SubjectContext.ESCUELA, 0.9, False),
        (SubjectContext.ESCUELA, None, False),
        (SubjectContext.PROYECTO_PERSONAL, 5.0, False),
        (SubjectContext.INTERES_LIBRE, 2.0, False),
    ],
)
def test_should_prompt_recall_check(
    context: SubjectContext,
    delta_t: float | None,
    expected: bool,
) -> None:
    assert should_prompt_recall_check(context, delta_t) is expected


def test_is_in_optimal_window_general_and_exam_crest() -> None:
    # Requiere al menos 1 día (>= 24h)
    assert is_in_optimal_window(None, 5.0) is False
    assert is_in_optimal_window(0.5, 5.0) is False

    # R = exp(-1.5 / 5.0) ≈ 0.7408 -> dentro de [0.65, 0.90]
    assert is_in_optimal_window(1.5, 5.0) is True
    # R = exp(-1.0 / 20.0) ≈ 0.9512 -> demasiado reciente (> 0.90)
    assert is_in_optimal_window(1.0, 20.0) is False
    # R = exp(-5.0 / 5.0) ≈ 0.3679 -> demasiado olvidado (< 0.65)
    assert is_in_optimal_window(5.0, 5.0) is False

    # Cresta de Cepeda con target_exam_date: RI = 20 días -> ventana [2.0, 5.0]
    # Aunque R = exp(-3.0 / 2.0) ≈ 0.22 (< 0.65), cae en [0.10*20, 0.25*20]
    assert (
        is_in_optimal_window(
            days_since_last_touch=3.0,
            stability_days=2.0,
            target_exam_date=date(2026, 6, 21),
            reference_date=date(2026, 6, 1),
        )
        is True
    )


def test_update_topic_memory_state_first_session() -> None:
    passive = update_topic_memory_state(
        stability_days=2.0,
        difficulty=0.5,
        review_count=0,
        progress_layer=ProgressLayer.PASIVO_DELEGADO,
        delayed_recall_check=None,
        days_since_last_touch=None,
    )
    assert passive.stability_days == 1.0
    assert passive.difficulty == 0.50

    active = update_topic_memory_state(
        stability_days=2.0,
        difficulty=0.5,
        review_count=0,
        progress_layer=ProgressLayer.CONSOLIDADO_GENERATIVO,
        delayed_recall_check=None,
        days_since_last_touch=None,
    )
    assert active.stability_days == 2.0
    assert active.difficulty == 0.50


def test_update_topic_memory_state_revisit_rules() -> None:
    effortful = update_topic_memory_state(
        stability_days=4.0,
        difficulty=0.50,
        review_count=2,
        progress_layer=ProgressLayer.CONSOLIDADO_GENERATIVO,
        delayed_recall_check=DelayedRecallCheck.EFFORTFUL_OK,
        days_since_last_touch=2.0,
    )
    good = update_topic_memory_state(
        stability_days=4.0,
        difficulty=0.50,
        review_count=2,
        progress_layer=ProgressLayer.CONSOLIDADO_GENERATIVO,
        delayed_recall_check=DelayedRecallCheck.GOOD,
        days_since_last_touch=2.0,
    )
    forgot = update_topic_memory_state(
        stability_days=1.5,
        difficulty=0.50,
        review_count=2,
        progress_layer=ProgressLayer.CONSOLIDADO_GENERATIVO,
        delayed_recall_check=DelayedRecallCheck.FORGOT,
        days_since_last_touch=2.0,
    )

    # effortful_ok da mayor salto de estabilidad que good
    assert effortful.stability_days > good.stability_days > 4.0
    assert effortful.difficulty == 0.52
    assert good.difficulty == 0.45

    # forgot reduce S con piso mínimo 1.0 y sube dificultad
    assert forgot.stability_days == 1.0
    assert forgot.difficulty == 0.60


def test_update_topic_memory_state_same_day_does_not_inflate_stability() -> None:
    same_day = update_topic_memory_state(
        stability_days=5.0,
        difficulty=0.45,
        review_count=3,
        progress_layer=ProgressLayer.CONSOLIDADO_GENERATIVO,
        delayed_recall_check=DelayedRecallCheck.EFFORTFUL_OK,
        days_since_last_touch=0.3,
    )
    assert same_day.stability_days == 5.0
    assert same_day.difficulty == 0.45


def test_apply_transfer_boost() -> None:
    boosted = apply_transfer_boost(stability_days=6.5, difficulty=0.40)
    assert boosted.stability_days == 13.0
    assert boosted.difficulty == 0.35

    clamped = apply_transfer_boost(stability_days=10.0, difficulty=0.12)
    assert clamped.difficulty == 0.10


@pytest.mark.parametrize(
    ("stability", "reviews", "xp", "expected_tier"),
    [
        (2.0, 0, 0, MasteryTier.SIN_INICIAR),
        (2.0, 1, 50, MasteryTier.BRONCE),
        (6.99, 2, 100, MasteryTier.BRONCE),
        (7.0, 3, 200, MasteryTier.PLATA),
        (20.99, 4, 300, MasteryTier.PLATA),
        (21.0, 5, 400, MasteryTier.ORO),
        (59.99, 6, 500, MasteryTier.ORO),
        (60.0, 7, 600, MasteryTier.CRISTAL),
    ],
)
def test_determine_mastery_tier(
    stability: float,
    reviews: int,
    xp: int,
    expected_tier: MasteryTier,
) -> None:
    assert determine_mastery_tier(stability, reviews, xp) == expected_tier


# ---------------------------------------------------------------------------
# Clasificadores conductuales: secuencia diaria y capas de progreso
# ---------------------------------------------------------------------------


def test_classify_daily_sequence() -> None:
    assert classify_daily_sequence([], current_subject_id=1, current_topic_id=10) == (
        DailySequenceType.BLOCKED
    )
    assert classify_daily_sequence([(1, 10)], current_subject_id=1, current_topic_id=10) == (
        DailySequenceType.BLOCKED
    )
    assert classify_daily_sequence([(1, 10)], current_subject_id=1, current_topic_id=11) == (
        DailySequenceType.INTERLEAVED_RELATED
    )
    assert classify_daily_sequence([(1, 10)], current_subject_id=2, current_topic_id=20) == (
        DailySequenceType.INTERLEAVED_CROSS_SUBJECT
    )
    # Si hay >= 2 temas en la misma materia y también otra materia, prioriza interleaved_related
    assert classify_daily_sequence(
        [(2, 20), (1, 10)],
        current_subject_id=1,
        current_topic_id=11,
    ) == DailySequenceType.INTERLEAVED_RELATED


def test_classify_progress_layer() -> None:
    # Nivel 3 siempre cae en pasivo_delegado
    assert (
        classify_progress_layer([ActivityType.RECUPERACION_ACTIVA], ai_delegation_level=3)
        == ProgressLayer.PASIVO_DELEGADO
    )
    # Solo pasiva cae en pasivo_delegado
    assert (
        classify_progress_layer([ActivityType.PASIVA], ai_delegation_level=0)
        == ProgressLayer.PASIVO_DELEGADO
    )
    # Recuperación activa o generativa con IA 0 o 1 -> consolidado_generativo
    assert (
        classify_progress_layer([ActivityType.RECUPERACION_ACTIVA], ai_delegation_level=1)
        == ProgressLayer.CONSOLIDADO_GENERATIVO
    )
    assert (
        classify_progress_layer(
            [ActivityType.PASIVA, ActivityType.GENERATIVA_ELABORATIVA],
            ai_delegation_level=0,
        )
        == ProgressLayer.CONSOLIDADO_GENERATIVO
    )
    # Ejemplos resueltos o IA Nivel 2 -> construccion_andamiaje
    assert (
        classify_progress_layer([ActivityType.EJEMPLOS_RESUELTOS], ai_delegation_level=0)
        == ProgressLayer.CONSTRUCCION_ANDAMIAJE
    )
    assert (
        classify_progress_layer([ActivityType.RECUPERACION_ACTIVA], ai_delegation_level=2)
        == ProgressLayer.CONSTRUCCION_ANDAMIAJE
    )


# ---------------------------------------------------------------------------
# Motor de Doble XP (Candado Anti-Trampa + Anti-Cramming) y niveles
# ---------------------------------------------------------------------------


def test_anti_cramming_factor() -> None:
    assert calculate_anti_cramming_factor(1) == 1.00
    assert calculate_anti_cramming_factor(2) == 1.00
    assert calculate_anti_cramming_factor(3) == 0.70
    assert calculate_anti_cramming_factor(4) == 0.30
    assert calculate_anti_cramming_factor(7) == 0.30

    with pytest.raises(ValueError):
        calculate_anti_cramming_factor(0)


def test_anti_cheat_lock_avatar_xp_invariant_to_ai_and_effort() -> None:
    session_autonomous = calculate_session_xp(
        duration_minutes=50,
        timer_mode=TimerMode.POMODORO_TO_FLOW,
        activities=[ActivityType.RECUPERACION_ACTIVA],
        medium=StudyMedium.PAPER_AND_SCREEN,
        ai_delegation_level=0,
        delayed_recall_check=DelayedRecallCheck.EFFORTFUL_OK,
        was_in_optimal_window=True,
        daily_sequence_type=DailySequenceType.INTERLEAVED_RELATED,
        same_topic_daily_block_index=1,
        applied_topics_count=1,
        perceived_effort=PerceivedEffort.FLUIDA,
    )
    session_delegated = calculate_session_xp(
        duration_minutes=50,
        timer_mode=TimerMode.POMODORO_TO_FLOW,
        activities=[ActivityType.RECUPERACION_ACTIVA],
        medium=StudyMedium.PAPER_AND_SCREEN,
        ai_delegation_level=3,
        delayed_recall_check=DelayedRecallCheck.EFFORTFUL_OK,
        was_in_optimal_window=True,
        daily_sequence_type=DailySequenceType.INTERLEAVED_RELATED,
        same_topic_daily_block_index=1,
        applied_topics_count=1,
        perceived_effort=PerceivedEffort.ME_ATORE,
    )

    # Avatar XP es idéntica (Candado Anti-Trampa)
    assert session_autonomous.avatar_xp_earned == session_delegated.avatar_xp_earned
    # Mastery XP cae a 0 en Nivel 3
    assert session_autonomous.mastery_xp_earned > 0
    assert session_delegated.mastery_xp_earned == 0


def test_daily_fatigue_cap_for_avatar_xp() -> None:
    # Ya lleva 240 min hoy -> solo 10 min aportan XP base de Avatar (round(25 * 10/25) = 10)
    partial_cap = calculate_session_xp(
        duration_minutes=50,
        timer_mode=TimerMode.POMODORO,
        activities=[ActivityType.EJECUCION_CONSTRUCCION],
        medium=StudyMedium.SCREEN_ONLY,
        ai_delegation_level=0,
        prior_daily_minutes=240,
    )
    assert partial_cap.avatar_xp_earned == 10
    assert partial_cap.mastery_xp_earned == 50

    # Ya alcanzó el tope de 250 min -> 0 XP base de Avatar
    full_cap = calculate_session_xp(
        duration_minutes=25,
        timer_mode=TimerMode.POMODORO,
        activities=[ActivityType.EJECUCION_CONSTRUCCION],
        medium=StudyMedium.SCREEN_ONLY,
        ai_delegation_level=0,
        prior_daily_minutes=250,
    )
    assert full_cap.avatar_xp_earned == 0
    assert full_cap.mastery_xp_earned == 25


def test_interleaved_avatar_bonus_awarded_once_per_day() -> None:
    first = calculate_session_xp(
        duration_minutes=25,
        timer_mode=TimerMode.POMODORO,
        activities=[ActivityType.EJECUCION_CONSTRUCCION],
        medium=StudyMedium.SCREEN_ONLY,
        ai_delegation_level=0,
        daily_sequence_type=DailySequenceType.INTERLEAVED_RELATED,
        interleaved_bonus_already_awarded_today=False,
    )
    second = calculate_session_xp(
        duration_minutes=25,
        timer_mode=TimerMode.POMODORO,
        activities=[ActivityType.EJECUCION_CONSTRUCCION],
        medium=StudyMedium.SCREEN_ONLY,
        ai_delegation_level=0,
        daily_sequence_type=DailySequenceType.INTERLEAVED_RELATED,
        interleaved_bonus_already_awarded_today=True,
    )
    assert first.avatar_xp_earned - second.avatar_xp_earned == 15
    assert first.mastery_xp_earned == second.mastery_xp_earned


def test_polynomial_level_curve_and_progress() -> None:
    assert xp_required_for_level(1) == 100
    assert xp_required_for_level(2) == 273
    assert xp_required_for_level(3) == 492

    p0 = calculate_level_progress(0)
    assert p0 == {
        "level": 1,
        "current_level_xp": 0,
        "xp_for_next_level": 100,
        "xp_into_level": 0,
        "progress_pct": 0.0,
    }

    p99 = calculate_level_progress(99)
    assert p99["level"] == 1
    assert p99["xp_into_level"] == 99
    assert p99["progress_pct"] == 99.0

    p100 = calculate_level_progress(100)
    assert p100["level"] == 2
    assert p100["current_level_xp"] == 100
    assert p100["xp_for_next_level"] == 273
    assert p100["xp_into_level"] == 0

    p373 = calculate_level_progress(373)
    assert p373["level"] == 3
    assert p373["current_level_xp"] == 373
    assert p373["xp_for_next_level"] == 492

    p865 = calculate_level_progress(865)
    assert p865["level"] == 4
    assert p865["current_level_xp"] == 865


def test_update_topic_memory_state_rejects_invalid_inputs() -> None:
    with pytest.raises(ValueError, match="stability_days"):
        update_topic_memory_state(
            stability_days=0.0,
            difficulty=0.5,
            review_count=1,
            progress_layer=ProgressLayer.CONSOLIDADO_GENERATIVO,
            delayed_recall_check=None,
            days_since_last_touch=0.2,
        )

    with pytest.raises(ValueError, match="review_count"):
        update_topic_memory_state(
            stability_days=2.0,
            difficulty=0.5,
            review_count=-1,
            progress_layer=ProgressLayer.CONSOLIDADO_GENERATIVO,
            delayed_recall_check=None,
            days_since_last_touch=None,
        )


def test_calculate_session_xp_validates_block_index_even_at_ai_level_3() -> None:
    with pytest.raises(ValueError, match="same_topic_daily_block_index"):
        calculate_session_xp(
            duration_minutes=25,
            timer_mode=TimerMode.POMODORO,
            activities=[ActivityType.PASIVA],
            medium=StudyMedium.SCREEN_ONLY,
            ai_delegation_level=3,
            same_topic_daily_block_index=0,
        )


def test_domain_module_has_no_framework_imports() -> None:
    import ast
    from pathlib import Path

    domain_path = Path(__file__).resolve().parent.parent / "app" / "domain.py"
    tree = ast.parse(domain_path.read_text(encoding="utf-8"))
    imported_roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported_roots.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported_roots.add(node.module.split(".")[0])

    forbidden = {"fastapi", "sqlalchemy", "pydantic", "psycopg"}
    assert imported_roots.isdisjoint(forbidden)


def test_architecture_layer_boundaries() -> None:
    """Verifica ausencia de acoplamiento cruzado entre routers y de FastAPI en services."""
    import ast
    from pathlib import Path

    app_dir = Path(__file__).resolve().parent.parent / "app"

    for router_file in (app_dir / "routers").glob("*.py"):
        if router_file.name == "__init__.py":
            continue
        tree = ast.parse(router_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("app.routers"), (
                    f"Import cruzado entre routers detectado en {router_file.name}: {node.module}"
                )

    for service_file in (app_dir / "services").glob("*.py"):
        if service_file.name == "__init__.py":
            continue
        tree = ast.parse(service_file.read_text(encoding="utf-8"))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith("fastapi")
                    assert not alias.name.startswith("app.routers")
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith("fastapi"), (
                    f"FastAPI importado en capa de servicios ({service_file.name})"
                )
                assert not node.module.startswith("app.routers"), (
                    f"Router importado en capa de servicios ({service_file.name})"
                )


# ---------------------------------------------------------------------------
# Modo Trabajo (HU-005): bloques, XP ética (SDT) y ausencia de recall DSR
# ---------------------------------------------------------------------------


def test_should_prompt_recall_check_never_for_work_mode() -> None:
    assert (
        should_prompt_recall_check(
            SubjectContext.ESCUELA,
            days_since_last_touch=3.0,
            tracking_mode=TrackingMode.WORK,
        )
        is False
    )
    assert should_prompt_recall_check(SubjectContext.TRABAJO, days_since_last_touch=5.0) is False


def test_suggest_work_block_type_and_work_progress_layer() -> None:
    # Sesiones manuales (sin pause_events / longest_focus_streak=None)
    assert suggest_work_block_type(interruptions_count=0, duration_minutes=45) == (
        WorkBlockType.PROFUNDO
    )
    assert suggest_work_block_type(interruptions_count=0, duration_minutes=25) == (
        WorkBlockType.PROFUNDO
    )
    assert suggest_work_block_type(interruptions_count=1, duration_minutes=50) == (
        WorkBlockType.PROFUNDO
    )
    assert suggest_work_block_type(interruptions_count=1, duration_minutes=45) == (
        WorkBlockType.FRAGMENTADO
    )
    assert suggest_work_block_type(interruptions_count=2, duration_minutes=60) == (
        WorkBlockType.FRAGMENTADO
    )
    assert suggest_work_block_type(interruptions_count=3, duration_minutes=60) == (
        WorkBlockType.FRAGMENTADO
    )
    assert suggest_work_block_type(interruptions_count=0, duration_minutes=15) == (
        WorkBlockType.SUPERFICIAL
    )
    assert suggest_work_block_type(interruptions_count=1, duration_minutes=15) == (
        WorkBlockType.FRAGMENTADO
    )

    # Con pause_events (`longest_focus_streak` disponible, HU-018)
    # 80m con 1 corte al min 10 (tramo máx. 70m, 2m pausa) -> Profundo
    streak_80m = calculate_longest_focus_streak(
        80,
        [{"type": "pause", "at_net_min": 10, "duration_sec": 120}],
    )
    assert streak_80m == 70
    assert (
        suggest_work_block_type(
            interruptions_count=1,
            duration_minutes=80,
            longest_focus_streak=streak_80m,
            break_minutes=0,
            paused_minutes=2,
        )
        == WorkBlockType.PROFUNDO
    )
    # 2 interrupciones pero tramo continuo >= 25m y pausas < 40% -> Profundo
    assert (
        suggest_work_block_type(
            interruptions_count=2,
            duration_minutes=60,
            longest_focus_streak=25,
            break_minutes=5,
            paused_minutes=10,
        )
        == WorkBlockType.PROFUNDO
    )
    # Pausas involuntarias == 40% (20 / (30 + 0 + 20) = 0.40) -> Fragmentado
    assert (
        suggest_work_block_type(
            interruptions_count=1,
            duration_minutes=30,
            longest_focus_streak=25,
            break_minutes=0,
            paused_minutes=20,
        )
        == WorkBlockType.FRAGMENTADO
    )
    # Con 5m de descanso intencional, 20 / 55 = 36.4% < 40% -> Profundo
    assert (
        suggest_work_block_type(
            interruptions_count=1,
            duration_minutes=30,
            longest_focus_streak=25,
            break_minutes=5,
            paused_minutes=20,
        )
        == WorkBlockType.PROFUNDO
    )
    # Tramo continuo < 25m o >= 3 interrupciones -> Fragmentado
    assert (
        suggest_work_block_type(
            interruptions_count=1,
            duration_minutes=40,
            longest_focus_streak=24,
            paused_minutes=2,
        )
        == WorkBlockType.FRAGMENTADO
    )
    assert (
        suggest_work_block_type(
            interruptions_count=3,
            duration_minutes=80,
            longest_focus_streak=60,
            paused_minutes=3,
        )
        == WorkBlockType.FRAGMENTADO
    )
    # Bloques < 20 min incluso con timeline -> Superficial (0 int.) o Fragmentado (>= 1 int.)
    assert (
        suggest_work_block_type(
            interruptions_count=0,
            duration_minutes=18,
            longest_focus_streak=18,
        )
        == WorkBlockType.SUPERFICIAL
    )
    assert (
        suggest_work_block_type(
            interruptions_count=1,
            duration_minutes=18,
            longest_focus_streak=12,
        )
        == WorkBlockType.FRAGMENTADO
    )

    assert classify_work_progress_layer(WorkBlockType.PROFUNDO) == ProgressLayer.TRABAJO_PROFUNDO
    assert (
        classify_work_progress_layer(WorkBlockType.FRAGMENTADO) == ProgressLayer.TRABAJO_FRAGMENTADO
    )
    assert (
        classify_work_progress_layer(WorkBlockType.SUPERFICIAL) == ProgressLayer.TRABAJO_FRAGMENTADO
    )

    with pytest.raises(ValueError, match="interruptions_count"):
        suggest_work_block_type(interruptions_count=-1, duration_minutes=30)
    with pytest.raises(ValueError, match="longest_focus_streak"):
        suggest_work_block_type(interruptions_count=0, duration_minutes=30, longest_focus_streak=-1)
    with pytest.raises(ValueError, match="break_minutes"):
        suggest_work_block_type(interruptions_count=0, duration_minutes=30, break_minutes=-1)
    with pytest.raises(ValueError, match="paused_minutes"):
        suggest_work_block_type(interruptions_count=0, duration_minutes=30, paused_minutes=-1)


def test_work_session_xp_protected_honesty_zero_mastery_and_daily_cap() -> None:
    verified_agent = calculate_work_session_xp(
        duration_minutes=50,
        timer_mode=TimerMode.FREE_STOPWATCH,
        activities=[WorkActivityType.PROGRAMACION],
        work_block_type=WorkBlockType.PROFUNDO,
        ai_delegation_level=2,
        perceived_effort=PerceivedEffort.FLUIDA,
        interruptions_count=0,
        post_energy_level=5,
    )
    opaque_and_stuck = calculate_work_session_xp(
        duration_minutes=50,
        timer_mode=TimerMode.FREE_STOPWATCH,
        activities=[WorkActivityType.DEPURACION_BUGFIX],
        work_block_type=WorkBlockType.PROFUNDO,
        ai_delegation_level=3,
        perceived_effort=PerceivedEffort.ME_ATORE,
        interruptions_count=4,
        post_energy_level=1,
    )

    # Honestidad Protegida: reportar IA opaca (Nv. 3), bloqueo o drenaje nunca penaliza Avatar XP
    assert verified_agent.avatar_xp_earned == opaque_and_stuck.avatar_xp_earned == 65
    # Maestría XP siempre es 0 en modo Trabajo
    assert verified_agent.mastery_xp_earned == 0
    assert opaque_and_stuck.mastery_xp_earned == 0

    # Tope diario saludable (~4 h = 250 min): evita premiar sobretrabajo
    capped = calculate_work_session_xp(
        duration_minutes=60,
        timer_mode=TimerMode.POMODORO_TO_FLOW,
        activities=[WorkActivityType.PROGRAMACION],
        work_block_type=WorkBlockType.PROFUNDO,
        ai_delegation_level=1,
        prior_daily_minutes=250,
    )
    assert capped.avatar_xp_earned == 0
    assert capped.mastery_xp_earned == 0


def test_normalize_tag_slug() -> None:
    assert normalize_tag_slug("#Alembic") == "alembic"
    assert normalize_tag_slug("  Docker Compose  ") == "docker-compose"
    assert normalize_tag_slug("Programación_IV") == "programacion-iv"
    assert normalize_tag_slug("  #Diseño---UX! ") == "diseno-ux"

    with pytest.raises(ValueError, match="vacía"):
        normalize_tag_slug("   ###  ")
    with pytest.raises(ValueError, match="letra o número"):
        normalize_tag_slug("!!!")


def test_evaluate_cognitive_debt_scores_risks_and_intention_gap() -> None:
    assert evaluate_cognitive_debt(None, AiDesignMode.TUTOR_ANDAMIAJE, 1) is None
    assert (
        evaluate_cognitive_debt(
            ProcessingModality.COPIA_PASIVA,
            AiDesignMode.GENERACION_AUTOMATICA,
            3,
            tracking_mode=TrackingMode.WORK,
        )
        is None
    )

    clean_no_ai = evaluate_cognitive_debt(
        ProcessingModality.EXTRACCION_ESFORZADA,
        AiDesignMode.SIN_IA,
        0,
    )
    assert clean_no_ai is not None
    assert clean_no_ai.score == 0
    assert clean_no_ai.risk == CognitiveDebtRisk.BAJA
    assert clean_no_ai.intention_processing_gap is False

    clean_tutor = evaluate_cognitive_debt(
        ProcessingModality.EXTRACCION_ESFORZADA,
        AiDesignMode.TUTOR_ANDAMIAJE,
        1,
    )
    assert clean_tutor is not None
    assert clean_tutor.score == 0
    assert clean_tutor.intention_processing_gap is False

    fluid_gap = evaluate_cognitive_debt(
        ProcessingModality.RECONOCIMIENTO_FLUIDO,
        AiDesignMode.TUTOR_ANDAMIAJE,
        2,
    )
    assert fluid_gap is not None
    assert fluid_gap.score == 55
    assert fluid_gap.risk == CognitiveDebtRisk.MODERADA
    assert fluid_gap.intention_processing_gap is True

    passive_gap = evaluate_cognitive_debt(
        ProcessingModality.COPIA_PASIVA,
        AiDesignMode.CO_DISENADOR,
        2,
    )
    assert passive_gap is not None
    assert passive_gap.score == 95
    assert passive_gap.risk == CognitiveDebtRisk.ALTA
    assert passive_gap.intention_processing_gap is True

    auto_gen = evaluate_cognitive_debt(
        ProcessingModality.COPIA_PASIVA,
        AiDesignMode.GENERACION_AUTOMATICA,
        3,
    )
    assert auto_gen is not None
    assert auto_gen.score == 100
    assert auto_gen.risk == CognitiveDebtRisk.ALTA
    assert auto_gen.intention_processing_gap is False


# ---------------------------------------------------------------------------
# Línea de tiempo intra-sesión, Ciclos Sostenidos 3:1 y equidad (HU-017)
# ---------------------------------------------------------------------------


def test_calculate_longest_focus_streak() -> None:
    # Sesiones históricas / manuales sin timeline -> None
    assert calculate_longest_focus_streak(50, None) is None

    # Sesión cronometrada sin eventos -> duración completa
    assert calculate_longest_focus_streak(50, []) == 50

    # Micro-pausa < 30 s (clic accidental) no corta la racha
    assert (
        calculate_longest_focus_streak(
            50,
            [{"type": "pause", "at_net_min": 20, "duration_sec": 12}],
        )
        == 50
    )

    # Pausa >= 30 s, break >= 30 s e interrupción explícita sí marcan cortes
    assert (
        calculate_longest_focus_streak(
            60,
            [
                {"type": "interruption", "at_net_min": 12, "duration_sec": 0},
                {"type": "pause", "at_net_min": 48, "duration_sec": 90},
            ],
        )
        == 36
    )
    assert (
        calculate_longest_focus_streak(
            50,
            [{"type": "break", "at_net_min": 25, "duration_sec": 300}],
        )
        == 25
    )

    # Eventos con at_net_min > duration (tras acortar hora fin) se acotan sin romper
    assert (
        calculate_longest_focus_streak(
            30,
            [{"type": "break", "at_net_min": 40, "duration_sec": 300}],
        )
        == 30
    )

    with pytest.raises(ValueError, match="duration_minutes"):
        calculate_longest_focus_streak(0, [])
    with pytest.raises(ValueError, match="at_net_min"):
        calculate_longest_focus_streak(30, [{"type": "pause", "at_net_min": -1, "duration_sec": 60}])
    with pytest.raises(ValueError, match="duration_sec"):
        calculate_longest_focus_streak(30, [{"type": "break", "at_net_min": 10, "duration_sec": -5}])


def test_sustained_cycle_proportional_3_to_1_boundaries() -> None:
    assert max_sustained_break_minutes(19) == 0
    assert max_sustained_break_minutes(20) == 6
    assert max_sustained_break_minutes(25) == 8
    assert max_sustained_break_minutes(30) == 10
    assert max_sustained_break_minutes(45) == 15
    assert max_sustained_break_minutes(90) == 15

    # 20 min -> 3..6 min (180..360 s)
    assert is_valid_sustained_break_seconds(20, 180, 20) is True
    assert is_valid_sustained_break_seconds(20, 360, 20) is True
    assert is_valid_sustained_break_seconds(20, 179, 20) is False
    assert is_valid_sustained_break_seconds(20, 361, 20) is False

    # 25 min -> 3..8 min (180..480 s)
    assert is_valid_sustained_break_seconds(25, 300, 25) is True
    assert is_valid_sustained_break_seconds(25, 480, 20) is True
    assert is_valid_sustained_break_seconds(25, 540, 25) is False

    # 45 min y 60 min -> tope máximo 15 min (900 s)
    assert is_valid_sustained_break_seconds(45, 900, 20) is True
    assert is_valid_sustained_break_seconds(45, 960, 20) is False
    assert is_valid_sustained_break_seconds(60, 900, 25) is True
    assert is_valid_sustained_break_seconds(60, 960, 25) is False

    # Tramos < 20 min nunca forman ciclo
    assert is_valid_sustained_break_seconds(19, 300, 25) is False
    assert is_valid_sustained_break_seconds(25, 300, 19) is False


def test_analyze_day_continuity_intra_only_chained_blocks_and_pause_isolation() -> None:
    # 1. Intra-sesión en Cronómetro Libre: 25m -> break 5m -> 25m = 2 bloques encadenados (+1 bono)
    intra_ok = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=1,
                start_time=time(9, 0),
                end_time=time(9, 50),
                actual_end_time=time(9, 55),
                duration_minutes=50,
                timer_mode=TimerMode.FREE_STOPWATCH,
                pause_events=(PauseEvent(PauseEventType.BREAK, at_net_min=25, duration_sec=300),),
            )
        ]
    )[1]
    assert intra_ok.longest_focus_streak_minutes == 25
    assert intra_ok.intra_session_cycles == 1
    assert intra_ok.inter_session_cycle is False
    assert intra_ok.sustained_cycles_count == 2
    assert intra_ok.has_flow_immersion is False
    assert intra_ok.continuity_bonuses_awarded == 1

    # 1b. Cadena de 3 bloques intra-sesión: 25m -> 5m -> 25m -> 5m -> 25m = 3 bloques encadenados (+2 bonos)
    three_blocks = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=101,
                start_time=time(10, 0),
                end_time=time(11, 15),
                actual_end_time=time(11, 25),
                duration_minutes=75,
                timer_mode=TimerMode.POMODORO,
                pause_events=(
                    PauseEvent(PauseEventType.BREAK, at_net_min=25, duration_sec=300),
                    PauseEvent(PauseEventType.BREAK, at_net_min=50, duration_sec=300),
                ),
            )
        ]
    )[101]
    assert three_blocks.intra_session_cycles == 2
    assert three_blocks.sustained_cycles_count == 3
    assert three_blocks.continuity_bonuses_awarded == 2

    # 1c. Cadena parcial: 25m -> 5m (válido) -> 25m -> 20m (excesivo) -> 25m = 2 bloques encadenados (+1 bono)
    partial_chain = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=102,
                start_time=time(10, 0),
                end_time=time(11, 15),
                actual_end_time=time(11, 40),
                duration_minutes=75,
                timer_mode=TimerMode.POMODORO,
                pause_events=(
                    PauseEvent(PauseEventType.BREAK, at_net_min=25, duration_sec=300),
                    PauseEvent(PauseEventType.BREAK, at_net_min=50, duration_sec=1200),
                ),
            )
        ]
    )[102]
    assert partial_chain.intra_session_cycles == 1
    assert partial_chain.sustained_cycles_count == 2
    assert partial_chain.continuity_bonuses_awarded == 1

    # 2. Pausa por distracción (`pause`) NUNCA cuenta como descanso intencional para encadenar
    intra_pause = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=2,
                start_time=time(9, 0),
                end_time=time(9, 50),
                actual_end_time=time(9, 55),
                duration_minutes=50,
                timer_mode=TimerMode.FREE_STOPWATCH,
                pause_events=(PauseEvent(PauseEventType.PAUSE, at_net_min=25, duration_sec=300),),
            )
        ]
    )[2]
    assert intra_pause.longest_focus_streak_minutes == 25
    assert intra_pause.sustained_cycles_count == 0

    # 3. Dos breaks seguidos en el mismo minuto neto se fusionan (5m + 5m = 10m > 8m para 25m)
    merged_break_too_long = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=3,
                start_time=time(9, 0),
                end_time=time(9, 50),
                actual_end_time=time(10, 0),
                duration_minutes=50,
                timer_mode=TimerMode.FREE_STOPWATCH,
                pause_events=(
                    PauseEvent(PauseEventType.BREAK, at_net_min=25, duration_sec=300),
                    PauseEvent(PauseEventType.BREAK, at_net_min=25, duration_sec=300),
                ),
            )
        ]
    )[3]
    assert merged_break_too_long.sustained_cycles_count == 0
    assert merged_break_too_long.continuity_bonuses_awarded == 0

    # 4. Dos sesiones separadas por 5 min NO se encadenan automáticamente (solo intra-sesión vía botón Descanso)
    separate_sessions = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=10,
                start_time=time(9, 0),
                end_time=time(9, 25),
                actual_end_time=time(9, 30),
                duration_minutes=25,
                timer_mode=TimerMode.POMODORO,
                pause_events=(PauseEvent(PauseEventType.PAUSE, at_net_min=10, duration_sec=300),),
            ),
            SessionTimingInput(
                session_id=11,
                start_time=time(9, 35),
                end_time=time(10, 0),
                actual_end_time=time(10, 0),
                duration_minutes=25,
                timer_mode=TimerMode.FREE_STOPWATCH,
                pause_events=(),
                tracking_mode=TrackingMode.WORK,
                work_block_type=WorkBlockType.PROFUNDO,
            ),
        ]
    )
    assert separate_sessions[10].sustained_cycles_count == 0
    assert separate_sessions[10].continuity_bonuses_awarded == 0
    assert separate_sessions[11].inter_session_cycle is False
    assert separate_sessions[11].sustained_cycles_count == 0
    assert separate_sessions[11].continuity_bonuses_awarded == 0

    # 5. Descanso al final sin retorno dentro de la misma sesión vale 0 (no enlaza con S2)
    trailing_only = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=20,
                start_time=time(10, 0),
                end_time=time(10, 25),
                actual_end_time=time(10, 30),
                duration_minutes=25,
                timer_mode=TimerMode.POMODORO,
                pause_events=(PauseEvent(PauseEventType.BREAK, at_net_min=25, duration_sec=300),),
            ),
            SessionTimingInput(
                session_id=21,
                start_time=time(10, 31),
                end_time=time(10, 56),
                actual_end_time=time(10, 56),
                duration_minutes=25,
                timer_mode=TimerMode.POMODORO,
                pause_events=(),
            ),
        ]
    )
    assert trailing_only[20].sustained_cycles_count == 0
    assert trailing_only[21].inter_session_cycle is False
    assert trailing_only[21].sustained_cycles_count == 0


def test_continuity_equity_no_double_count_and_daily_cap() -> None:
    # Equidad exacta en Estudio: 50m Flow Pomodoro == 50m Libre == 25m+5m+25m (intra-sesión) = 65 XP Avatar
    xp_pom_flow = calculate_session_xp(
        duration_minutes=50,
        timer_mode=TimerMode.POMODORO_TO_FLOW,
        activities=[ActivityType.EJECUCION_CONSTRUCCION],
        medium=StudyMedium.SCREEN_ONLY,
        ai_delegation_level=0,
    )
    xp_free_flow = calculate_session_xp(
        duration_minutes=50,
        timer_mode=TimerMode.FREE_STOPWATCH,
        activities=[ActivityType.EJECUCION_CONSTRUCCION],
        medium=StudyMedium.SCREEN_ONLY,
        ai_delegation_level=0,
    )
    xp_chained_50 = calculate_session_xp(
        duration_minutes=50,
        timer_mode=TimerMode.POMODORO,
        activities=[ActivityType.EJECUCION_CONSTRUCCION],
        medium=StudyMedium.SCREEN_ONLY,
        ai_delegation_level=0,
        continuity_bonuses_count=1,
        has_flow_immersion=False,
    )
    xp_isolated_25 = calculate_session_xp(
        duration_minutes=25,
        timer_mode=TimerMode.POMODORO,
        activities=[ActivityType.EJECUCION_CONSTRUCCION],
        medium=StudyMedium.SCREEN_ONLY,
        ai_delegation_level=0,
        continuity_bonuses_count=0,
    )
    assert xp_pom_flow.avatar_xp_earned == 65
    assert xp_free_flow.avatar_xp_earned == 65
    assert xp_chained_50.avatar_xp_earned == 65
    assert xp_isolated_25.avatar_xp_earned == 25  # Sesión aislada conserva 100% base (Honestidad Protegida)

    # Sin doble conteo Flow + Ciclo sobre el mismo bloque: 45m -> 10m break -> 45m = 2 bonos (no 3) y 2 bloques encadenados
    single_90_with_break = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=1,
                start_time=time(9, 0),
                end_time=time(10, 30),
                actual_end_time=time(10, 40),
                duration_minutes=90,
                timer_mode=TimerMode.FREE_STOPWATCH,
                pause_events=(PauseEvent(PauseEventType.BREAK, at_net_min=45, duration_sec=600),),
            )
        ]
    )[1]
    two_45_sessions = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=1,
                start_time=time(9, 0),
                end_time=time(9, 45),
                actual_end_time=time(9, 45),
                duration_minutes=45,
                timer_mode=TimerMode.FREE_STOPWATCH,
                pause_events=(),
            ),
            SessionTimingInput(
                session_id=2,
                start_time=time(9, 55),
                end_time=time(10, 40),
                actual_end_time=time(10, 40),
                duration_minutes=45,
                timer_mode=TimerMode.FREE_STOPWATCH,
                pause_events=(),
            ),
        ]
    )
    assert single_90_with_break.raw_continuity_bonuses == 2
    assert single_90_with_break.sustained_cycles_count == 2
    assert (
        two_45_sessions[1].continuity_bonuses_awarded
        + two_45_sessions[2].continuity_bonuses_awarded
        == 2
    )
    assert two_45_sessions[2].inter_session_cycle is False
    assert two_45_sessions[2].sustained_cycles_count == 0

    # Tope saludable diario: 5 bloques Flow de 40 min -> solo los primeros 4 reciben bono (+60 XP máx)
    five_blocks = analyze_day_continuity(
        [
            SessionTimingInput(
                session_id=idx + 1,
                start_time=time(8 + idx, 0),
                end_time=time(8 + idx, 40),
                actual_end_time=time(8 + idx, 40),
                duration_minutes=40,
                timer_mode=TimerMode.FREE_STOPWATCH,
                pause_events=(),
            )
            for idx in range(5)
        ]
    )
    awarded_list = [five_blocks[idx + 1].continuity_bonuses_awarded for idx in range(5)]
    assert awarded_list == [1, 1, 1, 1, 0]
    assert sum(awarded_list) == DAILY_CONTINUITY_BONUS_CAP


# ---------------------------------------------------------------------------
# Analítica transversal de foco, bandas y patrones de descanso (HU-016)
# ---------------------------------------------------------------------------


def test_hu016_telemetry_minute_bands_and_first_block_events() -> None:
    assert is_timed_telemetry_session(None, None, None) is False
    assert is_timed_telemetry_session(0, None, None) is True
    assert is_timed_telemetry_session(None, 5, None) is True
    assert is_timed_telemetry_session(None, None, []) is True

    assert classify_minute_band(0) == "0–10m"
    assert classify_minute_band(9) == "0–10m"
    assert classify_minute_band(10) == "10–20m"
    assert classify_minute_band(19) == "10–20m"
    assert classify_minute_band(20) == "20–30m"
    assert classify_minute_band(29) == "20–30m"
    assert classify_minute_band(30) == "30–45m"
    assert classify_minute_band(44) == "30–45m"
    assert classify_minute_band(45) == "45m+"
    assert classify_minute_band(90) == "45m+"

    # Sin timeline -> (None, None)
    assert extract_first_block_events(50, None) == (None, None)
    # Limpia -> (None, None)
    assert extract_first_block_events(50, []) == (None, None)

    # Ignora pause < 30 s y break en minuto 0; detecta primera distracción y primer break > 0
    first_dist, first_brk = extract_first_block_events(
        60,
        [
            {"type": "break", "at_net_min": 0, "duration_sec": 120},
            {"type": "pause", "at_net_min": 5, "duration_sec": 20},
            {"type": "interruption", "at_net_min": 14, "duration_sec": 0},
            {"type": "pause", "at_net_min": 32, "duration_sec": 180},
            {"type": "break", "at_net_min": 25, "duration_sec": 300},
            {"type": "break", "at_net_min": 45, "duration_sec": 300},
        ],
    )
    assert first_dist == 14
    assert first_brk == 25


def test_hu016_classify_break_pattern() -> None:
    assert (
        classify_break_pattern(
            sustained_cycles_count=0,
            break_minutes=None,
            paused_minutes=None,
            pause_events=None,
            interruptions_count=0,
        )
        is None
    )
    assert (
        classify_break_pattern(
            sustained_cycles_count=2,
            break_minutes=5,
            paused_minutes=2,
            pause_events=[{"type": "break", "at_net_min": 25, "duration_sec": 300}],
            interruptions_count=1,
        )
        == "chained"
    )
    assert (
        classify_break_pattern(
            sustained_cycles_count=0,
            break_minutes=4,
            paused_minutes=0,
            pause_events=[{"type": "break", "at_net_min": 20, "duration_sec": 240}],
            interruptions_count=0,
        )
        == "planned_break"
    )
    assert (
        classify_break_pattern(
            sustained_cycles_count=0,
            break_minutes=0,
            paused_minutes=0,
            pause_events=[],
            interruptions_count=0,
        )
        == "continuous"
    )
    assert (
        classify_break_pattern(
            sustained_cycles_count=0,
            break_minutes=0,
            paused_minutes=4,
            pause_events=[{"type": "pause", "at_net_min": 12, "duration_sec": 240}],
            interruptions_count=1,
        )
        == "with_distractions"
    )
    assert (
        classify_break_pattern(
            sustained_cycles_count=0,
            break_minutes=0,
            paused_minutes=0,
            pause_events=[{"type": "interruption", "at_net_min": 12, "duration_sec": 0}],
            interruptions_count=1,
        )
        == "with_distractions"
    )
