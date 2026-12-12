"""Pruebas unitarias deterministas y de arquitectura para app/gamification.py (HU-010)."""

from __future__ import annotations

import ast
from datetime import date, timedelta
import inspect
import json
from pathlib import Path

import pytest

from app.gamification import (
    ACHIEVEMENT_METRIC_KEYS,
    AchievementBranch,
    AchievementMetricsSnapshot,
    AchievementRule,
    CosmeticCategory,
    CurrencyCode,
    ItemRarity,
    UnlockSource,
    build_branch_progress,
    calculate_daily_coin_adjustment,
    calculate_daily_coins_total,
    calculate_safe_wallet_delta,
    compute_level_milestones_reached,
    evaluate_achievements,
    evaluate_consistency,
    iso_week_key,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------------------
# Economía continua anti-farming
# ---------------------------------------------------------------------------


def test_daily_coins_linear_phase_and_smooth_damping_after_4h() -> None:
    assert calculate_daily_coins_total(0) == 0
    assert calculate_daily_coins_total(25) == 10
    assert calculate_daily_coins_total(60) == 24
    assert calculate_daily_coins_total(240) == 96

    # Por encima de 4 h (240 min): amortiguamiento suave sin llegar nunca a 0
    coins_5h = calculate_daily_coins_total(300)
    coins_6h = calculate_daily_coins_total(360)
    coins_8h = calculate_daily_coins_total(480)
    assert coins_5h == 115  # 96 + round(48 * ln(1.5)) = 96 + 19
    assert coins_6h == 129  # 96 + round(48 * ln(2.0)) = 96 + 33
    assert coins_8h == 149  # 96 + round(48 * ln(3.0)) = 96 + 53
    assert coins_5h - 96 < 24  # Hora 5 vale menos que una hora base
    assert coins_6h - coins_5h < coins_5h - 96  # Rendimiento decreciente suave

    with pytest.raises(ValueError, match="total_daily_minutes"):
        calculate_daily_coins_total(-1)


def test_daily_coins_are_invariant_to_splitting_sessions() -> None:
    """Partir bloques de 50 min o 360 min en sesiones cortas da exactamente las mismas monedas."""
    # Caso A: 50 min seguidos vs 2x25 min vs 5x10 min
    single_50 = calculate_daily_coins_total(50)

    recorded_two = 0
    cumulative = 0
    for block in (25, 25):
        cumulative += block
        recorded_two += calculate_daily_coin_adjustment(cumulative, recorded_two)
    assert recorded_two == single_50

    recorded_five = 0
    for idx in range(1, 6):
        recorded_five += calculate_daily_coin_adjustment(idx * 10, recorded_five)
    assert recorded_five == single_50

    # Caso B: 360 min (6 h) en 1 sesión vs 6 sesiones de 60 min vs 12 sesiones de 30 min
    single_360 = calculate_daily_coins_total(360)
    recorded_twelve = 0
    for idx in range(1, 13):
        recorded_twelve += calculate_daily_coin_adjustment(idx * 30, recorded_twelve)
    assert recorded_twelve == single_360 == 129


def test_safe_wallet_delta_enforces_zero_floor_without_debt() -> None:
    assert calculate_safe_wallet_delta(100, 25) == (25, 125)
    assert calculate_safe_wallet_delta(100, -40) == (-40, 60)
    # Si ya gastó parte del saldo y luego borra una sesión antigua, nunca cae por debajo de 0
    assert calculate_safe_wallet_delta(20, -50) == (-20, 0)
    assert calculate_safe_wallet_delta(0, -15) == (0, 0)

    with pytest.raises(ValueError, match="current_balance"):
        calculate_safe_wallet_delta(-5, 10)


# ---------------------------------------------------------------------------
# Progresión RPG dual e hitos de nivel
# ---------------------------------------------------------------------------


def test_branch_progress_and_level_milestones() -> None:
    study = build_branch_progress("study", total_xp=373, total_minutes=210, session_count=5)
    assert study.mode == "study"
    assert study.level == 3
    assert study.xp_into_level == 0
    assert study.progress_pct == 0.0

    work = build_branch_progress("work", total_xp=50, total_minutes=60, session_count=1)
    assert work.level == 1
    assert work.progress_pct == 50.0

    assert compute_level_milestones_reached(1) == []
    assert compute_level_milestones_reached(4) == []
    assert compute_level_milestones_reached(5) == [5]
    assert compute_level_milestones_reached(12) == [5, 10]

    with pytest.raises(ValueError, match="level"):
        compute_level_milestones_reached(0)


# ---------------------------------------------------------------------------
# Ritmo sostenible (meta semanal flexible, ventana 14d y heatmap 28d)
# ---------------------------------------------------------------------------


def test_evaluate_consistency_flexible_weekly_goal_window_and_heatmap() -> None:
    # 2026-12-10 es jueves (ISO week 2026-W50)
    ref = date(2026, 12, 10)
    daily_activity = {
        # Semana actual (2026-W50): 4 días distintos -> cumple meta de 4
        date(2026, 12, 7): (30, 1),  # intensidad 1
        date(2026, 12, 8): (60, 2),  # intensidad 2
        date(2026, 12, 9): (150, 3),  # intensidad 3
        date(2026, 12, 10): (260, 4),  # intensidad 4
        # Semana anterior (2026-W49): solo 2 días -> no califica
        date(2026, 12, 1): (50, 1),
        date(2026, 12, 3): (50, 1),
        # Semana previa no consecutiva (2026-W47): 4 días -> sí califica (sin rachas punitivas)
        date(2026, 11, 16): (45, 1),
        date(2026, 11, 17): (45, 1),
        date(2026, 11, 18): (45, 1),
        date(2026, 11, 19): (45, 1),
    }

    snap = evaluate_consistency(daily_activity, weekly_days_goal=4, reference_date=ref)
    assert snap.weekly_days_goal == 4
    assert snap.active_days_this_week == 4
    assert snap.goal_met_this_week is True
    assert snap.rolling_14d_total_days == 14
    # En los últimos 14 días (2026-11-27 .. 2026-12-10): 4 días de W50 + 2 días de W49 = 6
    assert snap.rolling_14d_active_days == 6
    assert snap.qualifying_iso_weeks == ("2026-W47", "2026-W50")

    assert len(snap.heatmap_28d) == 28
    assert snap.heatmap_28d[0].day == ref - timedelta(days=27)
    assert snap.heatmap_28d[-1].day == ref
    by_day = {cell.day: cell for cell in snap.heatmap_28d}
    assert by_day[date(2026, 12, 6)].intensity == 0
    assert by_day[date(2026, 12, 7)].intensity == 1
    assert by_day[date(2026, 12, 8)].intensity == 2
    assert by_day[date(2026, 12, 9)].intensity == 3
    assert by_day[date(2026, 12, 10)].intensity == 4
    assert iso_week_key(ref) == "2026-W50"

    with pytest.raises(ValueError, match="weekly_days_goal"):
        evaluate_consistency({}, weekly_days_goal=8, reference_date=ref)


# ---------------------------------------------------------------------------
# Evaluador determinista de los 12 logros duales
# ---------------------------------------------------------------------------


def test_evaluate_all_twelve_dual_achievements() -> None:
    targets = {
        "arquitecto_esquemas": 10,
        "puente_conceptual": 5,
        "mente_en_papel": 15,
        "rescatista_olvido": 10,
        "fracaso_productivo": 1,
        "flujo_ininterrumpido": 10,
        "forjador_sistemas": 600,
        "codigo_auditado": 10,
        "pulso_consciente": 15,
        "navegante_niebla": 5,
        "mente_dual": 900,
        "ritmo_sostenible": 4,
    }
    rules = [
        AchievementRule(code=code, metric_key=ACHIEVEMENT_METRIC_KEYS[code], target_value=target)
        for code, target in targets.items()
    ]

    partial = AchievementMetricsSnapshot(
        study_pomodoro_to_flow_sessions=10,
        cross_subject_transfers=3,
        paper_successful_recall_sessions=15,
        optimal_window_sessions=4,
        productive_failure_topics=1,
        work_deep_uninterrupted_blocks=10,
        work_design_or_coding_minutes=300,
        work_testing_or_debug_sessions=10,
        work_post_energy_logged_sessions=15,
        work_stuck_ready_to_resume_sessions=5,
        total_study_minutes=1200,
        total_work_minutes=450,  # min(1200, 450) = 450 -> 50% de 900
        qualifying_iso_weeks_count=4,
    )
    evals = {item.code: item for item in evaluate_achievements(partial, rules)}

    assert evals["arquitecto_esquemas"].unlocked is True
    assert evals["puente_conceptual"].unlocked is False
    assert evals["puente_conceptual"].progress_pct == 60.0
    assert evals["fracaso_productivo"].unlocked is True
    assert evals["flujo_ininterrumpido"].unlocked is True
    assert evals["forjador_sistemas"].progress_pct == 50.0
    assert evals["codigo_auditado"].unlocked is True
    assert evals["pulso_consciente"].unlocked is True
    assert evals["navegante_niebla"].unlocked is True
    assert evals["mente_dual"].unlocked is False
    assert evals["mente_dual"].current_value == 450
    assert evals["mente_dual"].progress_pct == 50.0
    assert evals["ritmo_sostenible"].unlocked is True


# ---------------------------------------------------------------------------
# Guardas de arquitectura y Honestidad Protegida (AST)
# ---------------------------------------------------------------------------


def test_gamification_module_is_pure_and_enforces_anti_cheat_lock() -> None:
    module_path = PROJECT_ROOT / "app" / "gamification.py"
    tree = ast.parse(module_path.read_text(encoding="utf-8"))

    forbidden_prefixes = ("fastapi", "sqlalchemy", "starlette", "pydantic", "alembic")
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert not alias.name.startswith(forbidden_prefixes), (
                    f"app/gamification.py no debe importar {alias.name}"
                )
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert not node.module.startswith(forbidden_prefixes), (
                f"app/gamification.py no debe importar desde {node.module}"
            )

    # Candado Anti-Trampa: ninguna función económica recibe IA, esfuerzo ni olvido
    forbidden_params = {
        "ai_delegation_level",
        "ai_design_mode",
        "processing_modality",
        "perceived_effort",
        "delayed_recall_check",
    }
    for fn in (
        calculate_daily_coins_total,
        calculate_daily_coin_adjustment,
        calculate_safe_wallet_delta,
    ):
        params = set(inspect.signature(fn).parameters)
        assert params.isdisjoint(forbidden_params), (
            f"{fn.__name__} viola Honestidad Protegida al recibir {params & forbidden_params}"
        )


# ---------------------------------------------------------------------------
# Integridad del catálogo JSON inicial (data/gamification_catalog.json)
# ---------------------------------------------------------------------------


def test_gamification_catalog_json_integrity_and_counts() -> None:
    catalog_path = PROJECT_ROOT / "data" / "gamification_catalog.json"
    assert catalog_path.exists(), "Debe existir data/gamification_catalog.json"
    raw = json.loads(catalog_path.read_text(encoding="utf-8"))

    cosmetics = raw["cosmetic_items"]
    achievements = raw["achievements"]

    cosmetic_codes = [item["code"] for item in cosmetics]
    assert len(cosmetic_codes) == len(set(cosmetic_codes)), "Códigos de cosméticos duplicados"

    valid_categories = {c.value for c in CosmeticCategory}
    valid_rarities = {r.value for r in ItemRarity}
    valid_sources = {s.value for s in UnlockSource}
    valid_currencies = {c.value for c in CurrencyCode}
    valid_branches = {b.value for b in AchievementBranch}

    by_category: dict[str, list[dict[str, object]]] = {}
    cosmetics_by_code = {item["code"]: item for item in cosmetics}
    for item in cosmetics:
        assert item["category"] in valid_categories
        assert item["rarity"] in valid_rarities
        assert item["unlock_source"] in valid_sources
        if item["unlock_source"] == UnlockSource.SHOP.value:
            assert item["currency_code"] in valid_currencies
            assert isinstance(item["price"], int) and item["price"] > 0
        by_category.setdefault(item["category"], []).append(item)

    assert len(by_category["ui_theme"]) == 6
    assert len(by_category["emoji_badge"]) == 10
    assert len(by_category["title"]) == 19
    assert {"tokyo_night", "emblem_brain", "title_aprendiz"}.issubset(cosmetics_by_code)

    achievement_codes = [a["code"] for a in achievements]
    assert len(achievement_codes) == 12
    assert len(achievement_codes) == len(set(achievement_codes))
    assert set(achievement_codes) == set(ACHIEVEMENT_METRIC_KEYS)

    branch_counts = {"study": 0, "work": 0, "rare": 0}
    for ach in achievements:
        assert ach["branch"] in valid_branches
        branch_counts[ach["branch"]] += 1
        assert ach["target_value"] > 0
        title_code = ach["reward_title_code"]
        assert title_code in cosmetics_by_code
        assert cosmetics_by_code[title_code]["category"] == CosmeticCategory.TITLE.value
        assert cosmetics_by_code[title_code]["unlock_source"] == UnlockSource.ACHIEVEMENT.value

    assert branch_counts == {"study": 5, "work": 5, "rare": 2}
