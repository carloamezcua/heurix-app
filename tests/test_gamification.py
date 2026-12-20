"""Pruebas unitarias deterministas y de arquitectura para app/gamification.py (HU-010)."""

from __future__ import annotations

import ast
from collections.abc import Generator
from datetime import date, time, timedelta
import inspect
import json
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.database import engine, get_db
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
from app.main import app
from app.migrations import run_migrations
from app.models import (
    CurrencyLedger,
    SessionAppliedTopic,
    SessionTag,
    StudySession,
    Subject,
    Tag,
    Topic,
    UserAchievement,
    UserInventory,
    UserProfile,
    WalletBalance,
)
from app.seed import bootstrap_gamification
from app.services.gamification_service import ensure_gamification_bootstrap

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
    for theme in by_category["ui_theme"]:
        assert theme["unlock_source"] == UnlockSource.DEFAULT.value
        assert theme["price"] == 0
        assert theme["currency_code"] is None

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


# ---------------------------------------------------------------------------
# Pruebas de integración contra PostgreSQL 16 (API + servicio + recálculo)
# ---------------------------------------------------------------------------


@pytest.fixture(scope="module", autouse=True)
def _ensure_gamification_schema() -> None:
    run_migrations(engine)
    bootstrap_gamification()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    connection = engine.connect()
    outer_tx = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    session.execute(delete(UserAchievement))
    session.execute(delete(UserInventory))
    session.execute(delete(CurrencyLedger))
    session.execute(delete(WalletBalance))
    session.execute(delete(UserProfile))
    session.execute(delete(SessionTag))
    session.execute(delete(SessionAppliedTopic))
    session.execute(delete(StudySession))
    session.execute(delete(Topic))
    session.execute(delete(Subject))
    session.execute(delete(Tag))
    session.flush()

    try:
        yield session
    finally:
        session.close()
        outer_tx.rollback()
        connection.close()


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def test_profile_bootstrap_shop_buy_equip_and_zero_floor_on_delete(client: TestClient) -> None:
    # 1. Perfil inicial limpio con ítems base equipados
    profile_res = client.get("/api/profile")
    assert profile_res.status_code == 200
    profile = profile_res.json()
    assert profile["display_name"] == "Explorador"
    assert profile["weekly_days_goal"] == 4
    assert profile["minimal_mode"] is False
    assert profile["active_ui_theme_code"] == "tokyo_night"
    assert profile["active_emblem_code"] == "emblem_brain"
    assert profile["active_title_code"] == "title_aprendiz"
    assert profile["coins_balance"] == 0
    assert profile["gems_balance"] == 0
    assert profile["achievements_total"] == 12
    assert profile["achievements_unlocked"] == 0

    # 2. Crear proyecto en modo Trabajo y registrar 6 h (2 bloques de 3 h) -> 129 monedas exactas
    work_subj = client.post(
        "/api/subjects",
        json={
            "name": "Heurix Dev",
            "context": "Proyecto Personal",
            "tracking_mode": "work",
            "color": "#7dcfff",
            "weekly_goal_hours": 10,
        },
    ).json()

    day_a = date.today().isoformat()
    s1 = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": day_a,
            "start_time": "09:00",
            "end_time": "12:00",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 3,
            "perceived_effort": "me_atore",
            "notes": "Continuar en el endpoint de perfil",
        },
    )
    assert s1.status_code == 201
    assert s1.json()["gamification_delta"]["coins_delta"] == 72  # 180 min * 0.4

    s2 = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": day_a,
            "start_time": "14:00",
            "end_time": "17:00",
            "timer_mode": "free_stopwatch",
            "energy_level": 3,
            "activities": ["depuracion_bugfix"],
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
        },
    )
    assert s2.status_code == 201
    # 360 min totales -> 129 monedas exactas (delta = 129 - 72 = +57)
    assert s2.json()["gamification_delta"]["coins_delta"] == 57

    # 3. Los 6 temas UI son gratuitos por defecto y se equipan sin comprar (HU-026)
    shop_before = {item["code"]: item for item in client.get("/api/shop").json()["items"]}
    theme_items = [item for item in shop_before.values() if item["category"] == "ui_theme"]
    assert len(theme_items) == 6
    assert all(item["owned"] is True and item["price"] == 0 for item in theme_items)
    theme_eq = client.post("/api/inventory/nord_frost/equip")
    assert theme_eq.status_code == 200
    assert theme_eq.json()["active_ui_theme_code"] == "nord_frost"
    # Volver a tokyo_night
    assert client.post("/api/inventory/tokyo_night/equip").status_code == 200

    # Validaciones de tienda sobre cosméticos pagables: compra sin saldo (400), compra válida (201), duplicada (409)
    too_expensive = client.post("/api/shop/title_caminante_foco/buy")
    assert too_expensive.status_code == 400

    bought = client.post("/api/shop/emblem_owl/buy")
    assert bought.status_code == 201
    assert bought.json()["coins_balance"] == 49  # 129 - 80

    duplicate = client.post("/api/shop/emblem_owl/buy")
    assert duplicate.status_code == 409

    # Equipar ítem no poseído -> 400; equipar emblema comprado -> 200 y reemplaza el anterior
    assert client.post("/api/inventory/title_caminante_foco/equip").status_code == 400
    equipped = client.post("/api/inventory/emblem_owl/equip")
    assert equipped.status_code == 200
    assert equipped.json()["active_emblem_code"] == "emblem_owl"

    shop_items = {item["code"]: item for item in client.get("/api/shop").json()["items"]}
    assert shop_items["emblem_owl"]["owned"] is True
    assert shop_items["emblem_owl"]["equipped"] is True
    assert shop_items["emblem_brain"]["equipped"] is False

    # 4. Borrar ambas sesiones tras gastar monedas: saldo queda en piso 0 y compra sigue intacta
    assert client.delete(f"/api/sessions/{s1.json()['id']}").status_code == 204
    assert client.delete(f"/api/sessions/{s2.json()['id']}").status_code == 204

    after_delete = client.get("/api/profile").json()
    assert after_delete["coins_balance"] == 0
    assert after_delete["active_emblem_code"] == "emblem_owl"

    ledger = client.get("/api/wallet/ledger?limit=20").json()
    assert len(ledger) >= 4
    assert all(entry["balance_after"] >= 0 for entry in ledger)


def test_permanent_achievement_unlock_weekly_goal_and_analytics_sync(client: TestClient) -> None:
    study_subj = client.post(
        "/api/subjects",
        json={
            "name": "Álgebra",
            "context": "Escuela",
            "tracking_mode": "study",
            "color": "#7aa2f7",
            "weekly_goal_hours": 6,
        },
    ).json()
    topic = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Espacios Vectoriales"},
    ).json()

    day1 = date.today() - timedelta(days=2)
    day2 = date.today() - timedelta(days=1)

    # Sesión 1: honestamente "me_atore"
    s1 = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic["id"],
            "session_date": day1.isoformat(),
            "start_time": "10:00",
            "end_time": "10:50",
            "timer_mode": "pomodoro",
            "energy_level": 3,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 1,
            "perceived_effort": "me_atore",
        },
    )
    assert s1.status_code == 201
    assert s1.json()["gamification_delta"]["newly_unlocked_achievements"] == []

    # Sesión 2: recuerdo diferido exitoso -> desbloquea Fracaso Productivo (+15 gemas + título)
    s2 = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic["id"],
            "session_date": day2.isoformat(),
            "start_time": "10:00",
            "end_time": "10:50",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 4,
            "delayed_recall_check": "good",
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
        },
    )
    assert s2.status_code == 201
    delta = s2.json()["gamification_delta"]
    unlocked_codes = [a["code"] for a in delta["newly_unlocked_achievements"]]
    assert "fracaso_productivo" in unlocked_codes
    assert delta["gems_delta"] == 15

    # El título exclusivo se puede equipar de inmediato
    eq = client.post("/api/inventory/title_fracaso_productivo/equip")
    assert eq.status_code == 200
    assert eq.json()["active_title_code"] == "title_fracaso_productivo"

    # Editar sesión 2 para alargar duración ajusta monedas positivamente
    edited = client.put(
        f"/api/sessions/{s2.json()['id']}",
        json={"end_time": "11:15"},  # 50 min -> 75 min (+10 monedas)
    )
    assert edited.status_code == 200
    assert edited.json()["gamification_delta"]["coins_delta"] == 10

    # Borrar sesión 2 NO revoca el logro ni las 15 gemas (permanencia)
    assert client.delete(f"/api/sessions/{s2.json()['id']}").status_code == 204
    achievements = {a["code"]: a for a in client.get("/api/achievements").json()}
    assert achievements["fracaso_productivo"]["unlocked"] is True
    assert client.get("/api/profile").json()["gems_balance"] == 15

    # Actualizar meta semanal en perfil a 1 día -> otorga 5 gemas (idempotente) y sincroniza analytics
    upd = client.put(
        "/api/profile",
        json={"display_name": "Carlo", "weekly_days_goal": 1, "minimal_mode": True},
    )
    assert upd.status_code == 200
    upd_body = upd.json()
    assert upd_body["display_name"] == "Carlo"
    assert upd_body["minimal_mode"] is True
    assert upd_body["weekly_days_goal"] == 1
    assert upd_body["gems_balance"] == 20  # 15 logro + 5 meta semanal

    # Guardar de nuevo la misma meta NO duplica las 5 gemas
    upd_again = client.put("/api/profile", json={"weekly_days_goal": 1})
    assert upd_again.json()["gems_balance"] == 20

    analytics = client.get("/api/analytics/summary").json()
    assert analytics["kpis"]["weekly_consistency"]["weekly_days_goal"] == 1


def test_historical_backfill_is_idempotent_for_v12_upgrade(db_session: Session) -> None:
    """Simula migración de una instancia v1.2.0 con sesiones previas y perfil aún sin sincronizar."""
    subj = Subject(
        name="Cálculo Histórico",
        context="Escuela",
        tracking_mode="study",
        color="#7aa2f7",
        weekly_goal_hours=5.0,
    )
    db_session.add(subj)
    db_session.flush()

    sess = StudySession(
        subject_id=subj.id,
        topic_id=None,
        session_date=date(2026, 11, 20),
        start_time=time(9, 0),
        end_time=time(10, 0),
        duration_minutes=60,
        time_slot="Mañana",
        timer_mode="pomodoro",
        breaks_taken=0,
        interruptions_count=0,
        energy_level=4,
        activities=["recuperacion_activa"],
        medium="paper_and_screen",
        ai_delegation_level=0,
        perceived_effort="fluida",
        daily_sequence_type="blocked",
        same_topic_daily_block_index=1,
        progress_layer="consolidado_generativo",
        avatar_xp_earned=60,
        mastery_xp_earned=75,
    )
    db_session.add(sess)
    db_session.flush()

    profile = ensure_gamification_bootstrap(db_session, commit=False, sync_history=True)
    assert profile.history_synced_at is not None
    coins_wallet = db_session.get(WalletBalance, CurrencyCode.COINS.value)
    assert coins_wallet is not None
    assert coins_wallet.balance == 24  # 60 min * 0.4

    # Ejecutar bootstrap una segunda vez no duplica monedas
    ensure_gamification_bootstrap(db_session, commit=False, sync_history=True)
    assert coins_wallet.balance == 24


def test_hu026_upgrade_unlocks_existing_paid_ui_themes_idempotently(db_session: Session) -> None:
    """Simula instancia v2.0.3 con nord_frost marcado como shop/300 sin fila en inventario."""
    from sqlalchemy import select

    from app.models import CosmeticItem

    ensure_gamification_bootstrap(db_session, commit=False, sync_history=True)
    nord = db_session.scalar(select(CosmeticItem).where(CosmeticItem.code == "nord_frost"))
    assert nord is not None
    db_session.execute(delete(UserInventory).where(UserInventory.item_id == nord.id))
    nord.unlock_source = UnlockSource.SHOP.value
    nord.currency_code = CurrencyCode.COINS.value
    nord.price = 300
    db_session.flush()

    ensure_gamification_bootstrap(db_session, commit=False, sync_history=True)
    db_session.refresh(nord)
    assert nord.unlock_source == UnlockSource.DEFAULT.value
    assert nord.currency_code is None
    assert nord.price == 0
    inv = db_session.scalar(
        select(UserInventory).where(UserInventory.item_id == nord.id, UserInventory.is_shiny.is_(False))
    )
    assert inv is not None
    assert inv.acquired_via == UnlockSource.DEFAULT.value
