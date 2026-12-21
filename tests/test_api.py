"""Pruebas de integración de la API REST contra PostgreSQL 16 (aisladas por rollback)."""

from __future__ import annotations

from collections.abc import Generator
from datetime import date, timedelta

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.config import APP_VERSION
from app.database import engine, get_db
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


@pytest.fixture(scope="session", autouse=True)
def ensure_schema() -> None:
    """Garantiza que las migraciones Alembic y el catálogo base estén listos antes de la suite."""
    run_migrations(engine)
    bootstrap_gamification()


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Sesión PostgreSQL aislada mediante SAVEPOINT y rollback automático."""
    connection = engine.connect()
    outer_tx = connection.begin()
    session = Session(bind=connection, join_transaction_mode="create_savepoint")

    # Partir siempre de un estado vacío sin alterar datos persistentes fuera de la transacción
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
    """Cliente FastAPI respaldado por la sesión PostgreSQL aislada."""

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Salud del sistema
# ---------------------------------------------------------------------------


def test_health_endpoint(client: TestClient) -> None:
    res = client.get("/api/health")
    assert res.status_code == 200
    assert res.json() == {
        "status": "ok",
        "database": "connected",
        "version": APP_VERSION,
    }


# ---------------------------------------------------------------------------
# Materias (/api/subjects)
# ---------------------------------------------------------------------------


def test_subjects_crud_and_duplicate_conflict(client: TestClient) -> None:
    # Color inválido -> 422
    bad_color = client.post(
        "/api/subjects",
        json={"name": "Cálculo", "context": "Escuela", "color": "azul", "weekly_goal_hours": 5},
    )
    assert bad_color.status_code == 422

    # Crear materia
    created = client.post(
        "/api/subjects",
        json={
            "name": "Cálculo Integral",
            "context": "Escuela",
            "color": "#4F46E5",
            "weekly_goal_hours": 6,
        },
    )
    assert created.status_code == 201
    subj = created.json()
    assert subj["color"] == "#4f46e5"
    subj_id = subj["id"]

    # Duplicado -> 409
    dup = client.post(
        "/api/subjects",
        json={
            "name": "Cálculo Integral",
            "context": "Escuela",
            "color": "#4f46e5",
            "weekly_goal_hours": 4,
        },
    )
    assert dup.status_code == 409

    # Listar con agregaciones iniciales
    listed = client.get("/api/subjects")
    assert listed.status_code == 200
    items = listed.json()
    assert len(items) == 1
    assert items[0]["topic_count"] == 0
    assert items[0]["session_count"] == 0
    assert items[0]["brain_first_rate_pct"] is None

    # Obtener detalle y actualizar
    detail = client.get(f"/api/subjects/{subj_id}")
    assert detail.status_code == 200
    assert detail.json()["name"] == "Cálculo Integral"

    updated = client.put(f"/api/subjects/{subj_id}", json={"weekly_goal_hours": 8.5})
    assert updated.status_code == 200
    assert updated.json()["weekly_goal_hours"] == 8.5

    # Eliminar -> 204 y luego 404
    deleted = client.delete(f"/api/subjects/{subj_id}")
    assert deleted.status_code == 204
    assert client.get(f"/api/subjects/{subj_id}").status_code == 404


# ---------------------------------------------------------------------------
# Temas (/api/topics): jerarquía, ciclos, recall-status y merge
# ---------------------------------------------------------------------------


def test_topics_crud_hierarchy_cycles_and_recall_status(client: TestClient) -> None:
    s1 = client.post(
        "/api/subjects",
        json={"name": "Álgebra Lineal", "context": "Escuela", "color": "#2563eb", "weekly_goal_hours": 5},
    ).json()
    s2 = client.post(
        "/api/subjects",
        json={"name": "Proyecto Web", "context": "Proyecto Personal", "color": "#10b981", "weekly_goal_hours": 4},
    ).json()

    t1 = client.post("/api/topics", json={"subject_id": s1["id"], "name": "Espacios Vectoriales"}).json()
    t2 = client.post(
        "/api/topics",
        json={"subject_id": s1["id"], "name": "Bases y Dimensión", "parent_topic_id": t1["id"]},
    ).json()
    t3 = client.post(
        "/api/topics",
        json={"subject_id": s1["id"], "name": "Cambio de Base", "parent_topic_id": t2["id"]},
    ).json()

    # Mismo nombre en misma materia -> 409, en distinta materia -> 201
    assert (
        client.post("/api/topics", json={"subject_id": s1["id"], "name": "Espacios Vectoriales"}).status_code
        == 409
    )
    assert (
        client.post("/api/topics", json={"subject_id": s2["id"], "name": "Espacios Vectoriales"}).status_code
        == 201
    )

    # Auto-ciclo y ciclo indirecto (t1 -> t3 -> t2 -> t1) -> 400
    assert client.put(f"/api/topics/{t1['id']}", json={"parent_topic_id": t1["id"]}).status_code == 400
    assert client.put(f"/api/topics/{t1['id']}", json={"parent_topic_id": t3["id"]}).status_code == 400

    # Recall-status en tema nuevo -> False
    rc_new = client.get(f"/api/topics/{t1['id']}/recall-status")
    assert rc_new.status_code == 200
    assert rc_new.json()["show_recall_check"] is False
    assert rc_new.json()["days_since_last_touch"] is None

    # Tras una sesión hace 2 días -> recall-status True
    two_days_ago = (date.today() - timedelta(days=2)).isoformat()
    res = client.post(
        "/api/sessions",
        json={
            "subject_id": s1["id"],
            "topic_id": t1["id"],
            "session_date": two_days_ago,
            "start_time": "09:00",
            "end_time": "09:45",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert res.status_code == 201

    rc_revisit = client.get(f"/api/topics/{t1['id']}/recall-status").json()
    assert rc_revisit["show_recall_check"] is True
    assert rc_revisit["days_since_last_touch"] >= 1.0


def test_topics_merge_transactional(client: TestClient) -> None:
    s1 = client.post(
        "/api/subjects",
        json={"name": "Cálculo", "context": "Escuela", "color": "#4f46e5", "weekly_goal_hours": 6},
    ).json()
    s2 = client.post(
        "/api/subjects",
        json={"name": "Simulador Física", "context": "Proyecto Personal", "color": "#0ea5e9", "weekly_goal_hours": 3},
    ).json()

    src = client.post("/api/topics", json={"subject_id": s1["id"], "name": "Riemann"}).json()
    dst = client.post("/api/topics", json={"subject_id": s1["id"], "name": "Sumas de Riemann"}).json()

    # Sesiones en ambos temas
    client.post(
        "/api/sessions",
        json={
            "subject_id": s1["id"],
            "topic_id": src["id"],
            "session_date": "2026-11-10",
            "start_time": "09:00",
            "end_time": "09:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    client.post(
        "/api/sessions",
        json={
            "subject_id": s1["id"],
            "topic_id": dst["id"],
            "session_date": "2026-11-11",
            "start_time": "10:00",
            "end_time": "10:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["generativa_elaborativa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
        },
    )
    # Sesión de proyecto que enlaza AMBOS temas (prueba colisión de PK en merge)
    proj_sess = client.post(
        "/api/sessions",
        json={
            "subject_id": s2["id"],
            "session_date": "2026-11-12",
            "start_time": "16:00",
            "end_time": "16:45",
            "timer_mode": "free_stopwatch",
            "energy_level": 3,
            "activities": ["ejecucion_construccion"],
            "medium": "screen_only",
            "ai_delegation_level": 1,
            "perceived_effort": "retadora",
            "applied_topic_ids": [src["id"], dst["id"]],
        },
    )
    assert proj_sess.status_code == 201

    merged = client.post(f"/api/topics/{dst['id']}/merge", json={"source_topic_id": src["id"]})
    assert merged.status_code == 200
    data = merged.json()
    assert "Riemann" in data["merged_aliases"]
    assert data["review_count"] == 2
    assert data["applied_sessions_count"] == 1
    assert client.get(f"/api/topics/{src['id']}").status_code == 404

    # Todas las sesiones de s1 ahora pertenecen a dst
    s1_sessions = client.get("/api/sessions", params={"subject_id": s1["id"]}).json()
    assert len(s1_sessions) == 2
    assert all(sess["topic_id"] == dst["id"] for sess in s1_sessions)


# ---------------------------------------------------------------------------
# Sesiones (/api/sessions): validaciones, secuencia, DSR, transferencia, CSV
# ---------------------------------------------------------------------------


def test_sessions_lifecycle_dsr_transfer_preview_and_csv(client: TestClient) -> None:
    school = client.post(
        "/api/subjects",
        json={"name": "Estructuras de Datos", "context": "Escuela", "color": "#6366f1", "weekly_goal_hours": 6},
    ).json()
    project = client.post(
        "/api/subjects",
        json={"name": "Compilador Toy", "context": "Proyecto Personal", "color": "#14b8a6", "weekly_goal_hours": 4},
    ).json()

    t_trees = client.post("/api/topics", json={"subject_id": school["id"], "name": "Árboles B+"}).json()
    t_graphs = client.post("/api/topics", json={"subject_id": school["id"], "name": "Grafos Dirigidos"}).json()

    # Escuela exige topic_id -> 422
    no_topic = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "session_date": "2026-11-15",
            "start_time": "09:00",
            "end_time": "09:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert no_topic.status_code == 422

    # Actividades fuera de rango (0 o 3) o start == end -> 422
    assert (
        client.post(
            "/api/sessions",
            json={
                "subject_id": school["id"],
                "topic_id": t_trees["id"],
                "session_date": "2026-11-15",
                "start_time": "09:00",
                "end_time": "09:00",
                "timer_mode": "pomodoro",
                "energy_level": 4,
                "activities": ["recuperacion_activa"],
                "medium": "screen_only",
                "ai_delegation_level": 0,
                "perceived_effort": "fluida",
            },
        ).status_code
        == 422
    )

    # Preview no persiste
    preview = client.post(
        "/api/sessions/preview",
        json={
            "subject_id": school["id"],
            "topic_id": t_trees["id"],
            "session_date": "2026-11-15",
            "start_time": "09:00",
            "end_time": "09:50",
            "timer_mode": "pomodoro_to_flow",
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 1,
        },
    )
    assert preview.status_code == 200
    assert preview.json()["duration_minutes"] == 50
    assert preview.json()["progress_layer"] == "consolidado_generativo"
    assert client.get("/api/sessions").json() == []

    # Sesión 1 (Día 1, Árboles B+) -> blocked
    s1 = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "topic_id": t_trees["id"],
            "session_date": "2026-11-15",
            "start_time": "09:00",
            "end_time": "09:50",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 1,
            "perceived_effort": "retadora",
            "notes": "Árboles B+ sin apuntes",
        },
    )
    assert s1.status_code == 201
    assert s1.json()["daily_sequence_type"] == "blocked"

    # Sesión 2 (Día 1, Grafos Dirigidos) -> interleaved_related
    s2 = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "topic_id": t_graphs["id"],
            "session_date": "2026-11-15",
            "start_time": "11:00",
            "end_time": "11:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["generativa_elaborativa"],
            "medium": "screen_only",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert s2.status_code == 201
    assert s2.json()["daily_sequence_type"] == "interleaved_related"

    # Sesión 3 (Día 3, revisita de Árboles B+ con effortful_ok -> crece S)
    t_before_revisit = client.get(f"/api/topics/{t_trees['id']}").json()
    s3 = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "topic_id": t_trees["id"],
            "session_date": "2026-11-17",
            "start_time": "09:00",
            "end_time": "09:40",
            "timer_mode": "pomodoro",
            "energy_level": 5,
            "delayed_recall_check": "effortful_ok",
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert s3.status_code == 201
    assert s3.json()["days_since_last_touch"] == 2.0
    t_after_revisit = client.get(f"/api/topics/{t_trees['id']}").json()
    assert t_after_revisit["estimated_stability_days"] > t_before_revisit["estimated_stability_days"]

    # Sesión 4 (Proyecto Personal con Transferencia Aplicada hacia Árboles B+)
    s4 = client.post(
        "/api/sessions",
        json={
            "subject_id": project["id"],
            "session_date": "2026-11-18",
            "start_time": "19:00",
            "end_time": "20:00",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["ejecucion_construccion"],
            "medium": "screen_only",
            "ai_delegation_level": 1,
            "perceived_effort": "retadora",
            "applied_topic_ids": [t_trees["id"]],
        },
    )
    assert s4.status_code == 201
    t_after_transfer = client.get(f"/api/topics/{t_trees['id']}").json()
    assert t_after_transfer["mastery_xp"] == t_after_revisit["mastery_xp"] + 40
    assert t_after_transfer["estimated_stability_days"] == round(
        t_after_revisit["estimated_stability_days"] * 2.0, 2
    )

    # PUT recalcula duración y capa
    edited = client.put(
        f"/api/sessions/{s2.json()['id']}",
        json={"end_time": "12:00", "ai_delegation_level": 3},
    )
    assert edited.status_code == 200
    assert edited.json()["duration_minutes"] == 60
    assert edited.json()["progress_layer"] == "pasivo_delegado"
    assert edited.json()["mastery_xp_earned"] == 0

    # Exportación CSV con BOM UTF-8 y filtro de búsqueda
    csv_res = client.get("/api/sessions/export/csv", params={"search": "sin apuntes"})
    assert csv_res.status_code == 200
    assert csv_res.content.startswith(b"\xef\xbb\xbf")
    decoded = csv_res.content.decode("utf-8-sig")
    assert "Árboles B+ sin apuntes" in decoded
    assert len(decoded.strip().splitlines()) == 2  # encabezado + 1 fila filtrada

    # Eliminar sesión
    assert client.delete(f"/api/sessions/{s4.json()['id']}").status_code == 204


# ---------------------------------------------------------------------------
# Analítica (/api/analytics/summary): BD vacía y poblada
# ---------------------------------------------------------------------------


def test_analytics_summary_empty_db(client: TestClient) -> None:
    res = client.get("/api/analytics/summary")
    assert res.status_code == 200
    data = res.json()

    assert data["kpis"]["total_hours"] == 0.0
    assert data["kpis"]["consolidated_hours"] == 0.0
    assert data["kpis"]["total_sessions"] == 0
    assert data["kpis"]["brain_first_rate_pct"] is None
    assert data["kpis"]["delayed_retention_rate_pct"] is None
    assert data["kpis"]["avatar_progress"]["level"] == 1
    assert data["heatmap_time_energy"] == []
    assert data["optimal_review_map"] == []
    assert data["fluency_vs_retention_by_method"] == []
    assert data["ai_agency_by_subject"] == []
    assert data["ai_agency_weekly"] == []
    assert data["progress_accumulation_weekly"] == []
    assert data["sequence_and_medium_summary"] == {"by_sequence": [], "by_medium": []}


def test_analytics_summary_populated_illusion_gap_and_ai_proportions(client: TestClient) -> None:
    subj = client.post(
        "/api/subjects",
        json={"name": "Probabilidad", "context": "Escuela", "color": "#8b5cf6", "weekly_goal_hours": 5},
    ).json()
    t_passive = client.post("/api/topics", json={"subject_id": subj["id"], "name": "Teorema de Bayes"}).json()
    t_active = client.post("/api/topics", json={"subject_id": subj["id"], "name": "Variables Aleatorias"}).json()

    # Día 1: Tema pasivo (fluida + Nivel 3 + solo pantalla) -> revisita Día 3: forgot
    client.post(
        "/api/sessions",
        json={
            "subject_id": subj["id"],
            "topic_id": t_passive["id"],
            "session_date": "2026-11-10",
            "start_time": "21:00",
            "end_time": "21:30",
            "timer_mode": "free_stopwatch",
            "energy_level": 2,
            "activities": ["pasiva"],
            "medium": "screen_only",
            "ai_delegation_level": 3,
            "perceived_effort": "fluida",
        },
    )
    client.post(
        "/api/sessions",
        json={
            "subject_id": subj["id"],
            "topic_id": t_passive["id"],
            "session_date": "2026-11-12",
            "start_time": "10:00",
            "end_time": "10:30",
            "timer_mode": "pomodoro",
            "energy_level": 3,
            "delayed_recall_check": "forgot",
            "activities": ["ejemplos_resueltos"],
            "medium": "screen_only",
            "ai_delegation_level": 2,
            "perceived_effort": "pesada",
        },
    )

    # Día 1: Tema activo (retadora + Nivel 0 + papel+pantalla) -> revisita Día 3: effortful_ok
    client.post(
        "/api/sessions",
        json={
            "subject_id": subj["id"],
            "topic_id": t_active["id"],
            "session_date": "2026-11-10",
            "start_time": "09:00",
            "end_time": "09:50",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 5,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    client.post(
        "/api/sessions",
        json={
            "subject_id": subj["id"],
            "topic_id": t_active["id"],
            "session_date": "2026-11-12",
            "start_time": "09:00",
            "end_time": "09:40",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 4,
            "delayed_recall_check": "effortful_ok",
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 1,
            "perceived_effort": "retadora",
        },
    )

    res = client.get("/api/analytics/summary")
    assert res.status_code == 200
    data = res.json()

    # KPIs
    assert data["kpis"]["total_sessions"] == 4
    assert data["kpis"]["total_hours"] == 2.5  # 30 + 30 + 50 + 40 = 150 min
    assert data["kpis"]["consolidated_hours"] == 1.5  # 50 + 40 = 90 min
    assert data["kpis"]["brain_first_rate_pct"] == 50.0  # 2 de 4 sesiones en Niveles 0-1
    assert data["kpis"]["delayed_retention_rate_pct"] == 50.0  # 1 effortful_ok, 1 forgot

    # Gráfica 3 (Dumbbell): Ilusión de Competencia claramente revelada
    dumbbell = {item["activity"]: item for item in data["fluency_vs_retention_by_method"]}
    assert dumbbell["pasiva"]["fluency_rate_pct"] == 100.0
    assert dumbbell["pasiva"]["delayed_retention_rate_pct"] == 0.0
    assert dumbbell["recuperacion_activa"]["fluency_rate_pct"] == 0.0
    assert dumbbell["recuperacion_activa"]["delayed_retention_rate_pct"] == 100.0

    # Gráfica 4 (100% Stacked Bar): proporciones IA suman 100.0% exacto por materia y semana
    assert len(data["ai_agency_by_subject"]) == 1
    ai_subj = data["ai_agency_by_subject"][0]
    total_pct_subj = round(
        ai_subj["level_0_pct"] + ai_subj["level_1_pct"] + ai_subj["level_2_pct"] + ai_subj["level_3_pct"],
        1,
    )
    assert total_pct_subj == 100.0
    assert ai_subj["total_minutes"] == 150

    for wk in data["ai_agency_weekly"]:
        total_pct_wk = round(
            wk["level_0_pct"] + wk["level_1_pct"] + wk["level_2_pct"] + wk["level_3_pct"],
            1,
        )
        assert total_pct_wk == 100.0

    # Gráfica 2 (Ventana Óptima): ambos temas activos de Escuela aparecen
    assert len(data["optimal_review_map"]) == 2

    # Gráfica 5 (Capas semanales)
    assert len(data["progress_accumulation_weekly"]) == 1
    wk_layers = data["progress_accumulation_weekly"][0]
    assert wk_layers["consolidado_generativo_hours"] == 1.5
    assert wk_layers["construccion_andamiaje_hours"] == 0.5
    assert wk_layers["pasivo_delegado_hours"] == 0.5

    # Resumen por soporte físico: paper_and_screen (100%) vs screen_only (0%)
    by_medium = {item["category"]: item for item in data["sequence_and_medium_summary"]["by_medium"]}
    assert by_medium["paper_and_screen"]["delayed_retention_rate_pct"] == 100.0
    assert by_medium["screen_only"]["delayed_retention_rate_pct"] == 0.0


# ---------------------------------------------------------------------------
# Modo Trabajo (HU-005): tracking_mode, ΔE, ausencia de DSR y aislamiento
# ---------------------------------------------------------------------------


def test_work_mode_lifecycle_energy_delta_no_dsr_and_analytics_isolation(
    client: TestClient,
) -> None:
    study_subj = client.post(
        "/api/subjects",
        json={
            "name": "Bases de Datos",
            "context": "Escuela",
            "tracking_mode": "study",
            "color": "#4f46e5",
            "weekly_goal_hours": 5,
        },
    ).json()
    work_proj = client.post(
        "/api/subjects",
        json={
            "name": "Heurix v1.1",
            "context": "Trabajo",
            "tracking_mode": "work",
            "color": "#0284c7",
            "weekly_goal_hours": 10,
        },
    ).json()
    assert work_proj["tracking_mode"] == "work"

    study_topic = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Migraciones ACID"},
    ).json()
    work_milestone = client.post(
        "/api/topics",
        json={"subject_id": work_proj["id"], "name": "Integrar Alembic"},
    ).json()
    assert work_milestone["subject_tracking_mode"] == "work"

    # Un hito de Trabajo nunca pide micro-chequeo de evocación
    recall_status = client.get(f"/api/topics/{work_milestone['id']}/recall-status")
    assert recall_status.status_code == 200
    assert recall_status.json()["show_recall_check"] is False
    assert recall_status.json()["subject_tracking_mode"] == "work"

    # Mezclar actividades de Estudio en un proyecto Trabajo -> 422
    bad_work_act = client.post(
        "/api/sessions",
        json={
            "subject_id": work_proj["id"],
            "session_date": "2026-12-10",
            "start_time": "10:00",
            "end_time": "10:45",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "ai_delegation_level": 2,
            "perceived_effort": "fluida",
        },
    )
    assert bad_work_act.status_code == 422

    # Omitir medium en una materia de Estudio -> 422
    missing_study_medium = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": study_topic["id"],
            "session_date": "2026-12-10",
            "start_time": "09:00",
            "end_time": "09:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert missing_study_medium.status_code == 422

    # Preview de Trabajo: sin medium, sugiere bloque profundo, Maestría XP = 0
    work_preview = client.post(
        "/api/sessions/preview",
        json={
            "subject_id": work_proj["id"],
            "session_date": "2026-12-10",
            "start_time": "10:00",
            "end_time": "10:50",
            "timer_mode": "free_stopwatch",
            "interruptions_count": 0,
            "activities": ["programacion", "pruebas_revision"],
            "ai_delegation_level": 2,
            "perceived_effort": "fluida",
        },
    )
    assert work_preview.status_code == 200
    assert work_preview.json()["tracking_mode"] == "work"
    assert work_preview.json()["work_block_type"] == "profundo"
    assert work_preview.json()["progress_layer"] == "trabajo_profundo"
    assert work_preview.json()["mastery_xp_earned"] == 0
    assert work_preview.json()["avatar_xp_earned"] == 65

    # Crear sesión de Trabajo con post_energy_level (ΔE = -2) y transferencia a tema de Estudio
    created_work = client.post(
        "/api/sessions",
        json={
            "subject_id": work_proj["id"],
            "topic_id": work_milestone["id"],
            "session_date": "2026-12-10",
            "start_time": "10:00",
            "end_time": "10:50",
            "timer_mode": "free_stopwatch",
            "interruptions_count": 0,
            "energy_level": 5,
            "post_energy_level": 3,
            "activities": ["programacion", "pruebas_revision"],
            "ai_delegation_level": 2,
            "perceived_effort": "retadora",
            "applied_topic_ids": [study_topic["id"]],
            "notes": "Siguiente paso: probar downgrade base -> upgrade head",
        },
    )
    assert created_work.status_code == 201
    work_data = created_work.json()
    assert work_data["subject_tracking_mode"] == "work"
    assert work_data["medium"] is None
    assert work_data["work_block_type"] == "profundo"
    assert work_data["post_energy_level"] == 3
    assert work_data["energy_delta"] == -2
    assert work_data["mastery_xp_earned"] == 0
    assert work_data["avatar_xp_earned"] == 90  # 50 base + 15 foco profundo + 25 transferencia

    # El hito de Trabajo NO altera DSR ni acumula Maestría XP
    milestone_after = client.get(f"/api/topics/{work_milestone['id']}").json()
    assert milestone_after["review_count"] == 0
    assert milestone_after["mastery_xp"] == 0
    assert milestone_after["mastery_tier"] == "Sin_Iniciar"

    # El tema de Estudio aplicado en el proyecto real SÍ recibe transferencia (+40 Maestría XP)
    study_topic_after = client.get(f"/api/topics/{study_topic['id']}").json()
    assert study_topic_after["mastery_xp"] == 40
    assert study_topic_after["estimated_stability_days"] == 4.0

    # Filtrado por tracking_mode en sesiones, analítica y CSV
    only_work = client.get("/api/sessions", params={"tracking_mode": "work"}).json()
    assert len(only_work) == 1

    work_analytics = client.get("/api/analytics/summary", params={"tracking_mode": "work"}).json()
    assert work_analytics["kpis"]["total_sessions"] == 1
    assert work_analytics["kpis"]["consolidated_hours"] == 0.83  # 50 min profundos
    assert work_analytics["optimal_review_map"] == []
    assert work_analytics["fluency_vs_retention_by_method"] == []
    assert work_analytics["sequence_and_medium_summary"] == {"by_sequence": [], "by_medium": []}
    assert work_analytics["heatmap_time_energy"][0]["avg_energy_delta"] == -2.0

    csv_work = client.get("/api/sessions/export/csv", params={"tracking_mode": "work"})
    assert csv_work.status_code == 200
    assert 'filename="heurix_sessions.csv"' in csv_work.headers["content-disposition"]
    csv_text = csv_work.content.decode("utf-8-sig")
    assert "modo_seguimiento" in csv_text
    assert "profundo" in csv_text


# ---------------------------------------------------------------------------
# Etiquetas transversales y analítica de Trabajo (HU-006)
# ---------------------------------------------------------------------------


def test_tags_crud_normalization_session_filtering_and_work_analytics_series(
    client: TestClient,
) -> None:
    # Crear etiqueta explícita y validar duplicado por slug normalizado
    t1 = client.post("/api/tags", json={"name": "#Docker Compose"})
    assert t1.status_code == 201
    assert t1.json()["slug"] == "docker-compose"
    dup = client.post("/api/tags", json={"name": "docker-compose"})
    assert dup.status_code == 409

    proj = client.post(
        "/api/subjects",
        json={
            "name": "Heurix Core",
            "context": "Trabajo",
            "tracking_mode": "work",
            "color": "#0ea5e9",
            "weekly_goal_hours": 10,
        },
    ).json()

    # Sesión 1 (Día 1, 2h, 0 int, profunda, fluida, ΔE=0) con tags normalizados
    s1 = client.post(
        "/api/sessions",
        json={
            "subject_id": proj["id"],
            "session_date": "2026-12-08",
            "start_time": "09:00",
            "end_time": "11:00",
            "timer_mode": "pomodoro_to_flow",
            "interruptions_count": 0,
            "energy_level": 5,
            "post_energy_level": 5,
            "work_block_type": "profundo",
            "activities": ["programacion"],
            "ai_delegation_level": 2,
            "perceived_effort": "fluida",
            "tags": ["Docker Compose", "#Alembic", "alembic"],
        },
    )
    assert s1.status_code == 201
    assert [t["slug"] for t in s1.json()["tags"]] == ["alembic", "docker-compose"]

    # Sesión 2 (Día 1, 2.5h, 4 int, fragmentada, me_atore, ΔE=-2 -> día suma 4.5h)
    s2 = client.post(
        "/api/sessions",
        json={
            "subject_id": proj["id"],
            "session_date": "2026-12-08",
            "start_time": "14:00",
            "end_time": "16:30",
            "timer_mode": "free_stopwatch",
            "interruptions_count": 4,
            "energy_level": 3,
            "post_energy_level": 1,
            "work_block_type": "fragmentado",
            "activities": ["depuracion_bugfix"],
            "ai_delegation_level": 3,
            "perceived_effort": "me_atore",
            "tags": ["alembic"],
        },
    )
    assert s2.status_code == 201

    # /api/tags ordena por frecuencia (alembic=2 primero, docker-compose=1 después)
    all_tags = client.get("/api/tags").json()
    assert [t["slug"] for t in all_tags] == ["alembic", "docker-compose"]
    assert all_tags[0]["session_count"] == 2
    assert all_tags[1]["session_count"] == 1

    # Filtrado por etiqueta en /api/sessions y /api/analytics/summary
    filtered_sessions = client.get("/api/sessions", params={"tag": "#Docker Compose"}).json()
    assert len(filtered_sessions) == 1
    assert filtered_sessions[0]["id"] == s1.json()["id"]

    work_summary = client.get("/api/analytics/summary", params={"tracking_mode": "work"}).json()
    filtered_tag_summary = client.get(
        "/api/analytics/summary",
        params={"tracking_mode": "work", "tag": "docker-compose"},
    ).json()
    # El nivel/XP de Avatar es global: filtrar por tag o modo no lo encoge
    assert filtered_tag_summary["kpis"]["total_sessions"] == 1
    assert (
        filtered_tag_summary["kpis"]["avatar_progress"]["total_xp"]
        == work_summary["kpis"]["avatar_progress"]["total_xp"]
    )
    assert work_summary["kpis"]["avg_energy_delta"] == -1.0
    assert work_summary["kpis"]["work_verified_agency_rate_pct"] == 50.0
    assert work_summary["kpis"]["work_deep_block_rate_pct"] == 50.0

    # Gráfica Trabajo 1: Fragmentación
    frag_by_label = {
        b["bucket_label"]: b for b in work_summary["work_fragmentation_impact"]
    }
    assert frag_by_label["0 int."]["fluida_pct"] == 100.0
    assert frag_by_label["0 int."]["avg_energy_delta"] == 0.0
    assert frag_by_label["3+ int."]["me_atore_pct"] == 100.0
    assert frag_by_label["3+ int."]["avg_energy_delta"] == -2.0

    # Gráfica Trabajo 2: Saturación Diaria (1 día con 4.5h totales, 2h profundas, ΔE=-1.0)
    assert len(work_summary["work_daily_saturation"]) == 1
    day_point = work_summary["work_daily_saturation"][0]
    assert day_point["total_work_hours"] == 4.5
    assert day_point["deep_hours"] == 2.0
    assert day_point["avg_energy_delta"] == -1.0
    assert day_point["drain_or_stuck_rate_pct"] == 50.0

    # CSV incluye columna etiquetas
    csv_res = client.get("/api/sessions/export/csv", params={"tag": "alembic"})
    assert csv_res.status_code == 200
    csv_text = csv_res.content.decode("utf-8-sig")
    assert "etiquetas" in csv_text
    assert "docker-compose" in csv_text

    # Eliminar etiqueta no elimina las sesiones
    del_tag = client.delete(f"/api/tags/{t1.json()['id']}")
    assert del_tag.status_code == 204
    assert len(client.get("/api/sessions").json()) == 2


def test_branding_favicon_and_header_icon_assets(client: TestClient) -> None:
    """Verifica que el favicon, icono HX, CSS hx-* y cliente estén libres de marca legada."""
    fav = client.get("/favicon.ico")
    assert fav.status_code == 200
    assert fav.headers["content-type"].startswith("image/png")
    assert fav.content.startswith(b"\x89PNG\r\n\x1a\n")

    icon = client.get("/static/img/heurix-icon.png")
    assert icon.status_code == 200
    assert icon.headers["content-type"].startswith("image/png")

    legacy_brand = "study" + "tracker"

    home = client.get("/")
    assert home.status_code == 200
    assert "/static/img/heurix-favicon.png" in home.text
    assert "/static/img/heurix-icon.png" in home.text
    assert "hx-card" in home.text
    assert "st-card" not in home.text
    assert legacy_brand not in home.text.lower()

    styles = client.get("/static/css/styles.css")
    assert styles.status_code == 200
    assert ".hx-card" in styles.text
    assert ".st-card" not in styles.text
    assert legacy_brand not in styles.text.lower()

    timer_js = client.get("/static/js/timer.js")
    assert timer_js.status_code == 200
    assert "Heurix — Espejo Analítico" in timer_js.text
    assert "heurix_active_timer_v1" in timer_js.text
    assert legacy_brand not in timer_js.text.lower()


# ---------------------------------------------------------------------------
# Integridad de datos, recálculo cronológico, zona horaria e invariantes (HU-013)
# ---------------------------------------------------------------------------


def test_delete_session_reverts_dsr_mastery_and_transfer_boosts(client: TestClient) -> None:
    school = client.post(
        "/api/subjects",
        json={"name": "Sistemas Operativos", "context": "Escuela", "color": "#4f46e5", "weekly_goal_hours": 5},
    ).json()
    project = client.post(
        "/api/subjects",
        json={"name": "Kernel Lab", "context": "Proyecto Personal", "color": "#0ea5e9", "weekly_goal_hours": 4},
    ).json()
    topic = client.post(
        "/api/topics",
        json={"subject_id": school["id"], "name": "Planificación CPU"},
    ).json()

    s1 = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "topic_id": topic["id"],
            "session_date": "2026-11-10",
            "start_time": "09:00",
            "end_time": "09:50",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    ).json()
    t_after_s1 = client.get(f"/api/topics/{topic['id']}").json()

    s2 = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "topic_id": topic["id"],
            "session_date": "2026-11-12",
            "start_time": "09:00",
            "end_time": "09:40",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "delayed_recall_check": "effortful_ok",
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    ).json()
    t_after_s2 = client.get(f"/api/topics/{topic['id']}").json()

    s3_transfer = client.post(
        "/api/sessions",
        json={
            "subject_id": project["id"],
            "session_date": "2026-11-13",
            "start_time": "16:00",
            "end_time": "17:00",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["ejecucion_construccion"],
            "medium": "screen_only",
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
            "applied_topic_ids": [topic["id"]],
        },
    ).json()
    t_after_s3 = client.get(f"/api/topics/{topic['id']}").json()
    assert t_after_s3["mastery_xp"] == t_after_s2["mastery_xp"] + 40
    assert t_after_s3["estimated_stability_days"] == round(t_after_s2["estimated_stability_days"] * 2.0, 2)

    # 1. Borrar transferencia -> revierte +40 XP y salto 2x de estabilidad
    assert client.delete(f"/api/sessions/{s3_transfer['id']}").status_code == 204
    t_revert_s3 = client.get(f"/api/topics/{topic['id']}").json()
    assert t_revert_s3["mastery_xp"] == t_after_s2["mastery_xp"]
    assert t_revert_s3["estimated_stability_days"] == t_after_s2["estimated_stability_days"]
    assert t_revert_s3["applied_sessions_count"] == 0

    # 2. Borrar revisita s2 -> vuelve exactamente al estado tras s1
    assert client.delete(f"/api/sessions/{s2['id']}").status_code == 204
    t_revert_s2 = client.get(f"/api/topics/{topic['id']}").json()
    assert t_revert_s2["review_count"] == 1
    assert t_revert_s2["mastery_xp"] == t_after_s1["mastery_xp"]
    assert t_revert_s2["estimated_stability_days"] == t_after_s1["estimated_stability_days"]
    assert t_revert_s2["last_reviewed_at"] == t_after_s1["last_reviewed_at"]

    # 3. Borrar s1 -> tema vuelve a Sin_Iniciar limpio
    assert client.delete(f"/api/sessions/{s1['id']}").status_code == 204
    t_empty = client.get(f"/api/topics/{topic['id']}").json()
    assert t_empty["review_count"] == 0
    assert t_empty["mastery_xp"] == 0
    assert t_empty["mastery_tier"] == "Sin_Iniciar"
    assert t_empty["estimated_stability_days"] == 2.0
    assert t_empty["last_reviewed_at"] is None


def test_update_and_backdated_session_recalculate_dsr_transfers_and_day_sequence(
    client: TestClient,
) -> None:
    school = client.post(
        "/api/subjects",
        json={"name": "Álgebra Lineal", "context": "Escuela", "color": "#6366f1", "weekly_goal_hours": 5},
    ).json()
    t1 = client.post("/api/topics", json={"subject_id": school["id"], "name": "Espacios Vectoriales"}).json()
    t2 = client.post("/api/topics", json={"subject_id": school["id"], "name": "Valores Propios"}).json()

    # Registrar primero la revisita del día 3 (como ocurre al importar o capturar fuera de orden)
    s_later = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "topic_id": t1["id"],
            "session_date": "2026-11-17",
            "start_time": "10:00",
            "end_time": "10:40",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "delayed_recall_check": "effortful_ok",
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
            "applied_topic_ids": [t2["id"]],
        },
    ).json()
    assert s_later["days_since_last_touch"] is None
    assert client.get(f"/api/topics/{t2['id']}").json()["mastery_xp"] == 40

    # Insertar sesión pasada en día 1 -> s_later se recalcula cronológicamente
    s_earlier = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "topic_id": t1["id"],
            "session_date": "2026-11-15",
            "start_time": "09:00",
            "end_time": "09:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    ).json()
    s_later_reloaded = client.get(f"/api/sessions/{s_later['id']}").json()
    assert s_later_reloaded["days_since_last_touch"] == 2.04  # 49 horas = 2.04 días
    t1_after_backdate = client.get(f"/api/topics/{t1['id']}").json()
    assert t1_after_backdate["review_count"] == 2
    assert t1_after_backdate["estimated_stability_days"] > 2.0

    # Preview en hora previa del mismo día respeta orden cronológico (blocked)
    earlier_preview = client.post(
        "/api/sessions/preview",
        json={
            "subject_id": school["id"],
            "topic_id": t2["id"],
            "session_date": "2026-11-15",
            "start_time": "08:00",
            "end_time": "08:30",
            "timer_mode": "pomodoro",
            "activities": ["generativa_elaborativa"],
            "medium": "screen_only",
            "ai_delegation_level": 0,
        },
    )
    assert earlier_preview.status_code == 200
    assert earlier_preview.json()["daily_sequence_type"] == "blocked"

    # Añadir segunda sesión del día 1 para t2 -> interleaved_related
    s_day1_t2 = client.post(
        "/api/sessions",
        json={
            "subject_id": school["id"],
            "topic_id": t2["id"],
            "session_date": "2026-11-15",
            "start_time": "11:00",
            "end_time": "11:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["generativa_elaborativa"],
            "medium": "screen_only",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    ).json()
    assert s_day1_t2["daily_sequence_type"] == "interleaved_related"

    # Editar s_later: quitar transferencia a t2 y cambiar recall a forgot
    upd_later = client.put(
        f"/api/sessions/{s_later['id']}",
        json={"applied_topic_ids": [], "delayed_recall_check": "forgot"},
    )
    assert upd_later.status_code == 200
    t1_after_forgot = client.get(f"/api/topics/{t1['id']}").json()
    assert t1_after_forgot["estimated_stability_days"] == 1.0  # max(1.0, 2.0 * 0.45)
    t2_after_unlink = client.get(f"/api/topics/{t2['id']}").json()
    assert t2_after_unlink["applied_sessions_count"] == 0
    assert t2_after_unlink["mastery_xp"] == s_day1_t2["mastery_xp_earned"]

    # Mover s_earlier al día 14 -> s_day1_t2 pasa de interleaved_related a blocked
    moved = client.put(
        f"/api/sessions/{s_earlier['id']}",
        json={"session_date": "2026-11-14"},
    )
    assert moved.status_code == 200
    s_day1_t2_after = client.get(f"/api/sessions/{s_day1_t2['id']}").json()
    assert s_day1_t2_after["daily_sequence_type"] == "blocked"
    assert s_day1_t2_after["mastery_xp_earned"] < s_day1_t2["mastery_xp_earned"]


def test_local_timezone_clock_prevents_utc_week_rollover(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from datetime import datetime
    from datetime import time as dt_time
    from zoneinfo import ZoneInfo

    from app.config import Settings
    import app.routers.analytics as analytics_router
    from app.time_utils import combine_session_datetime, to_local_date

    # Validar rechazo de zona horaria inválida en Settings
    with pytest.raises(ValueError):
        Settings(app_timezone="Invalid/Not_A_Zone")

    # Domingo 2026-12-13 20:30 en America/Mexico_City ya es Lunes 2026-12-14 02:30 UTC
    mx_tz = ZoneInfo("America/Mexico_City")
    sunday_night_local = datetime(2026, 12, 13, 20, 30, tzinfo=mx_tz)
    combined_utc = combine_session_datetime(date(2026, 12, 13), dt_time(20, 0), tz=mx_tz)
    assert combined_utc.day == 14
    assert to_local_date(combined_utc, tz=mx_tz) == date(2026, 12, 13)

    monkeypatch.setattr(analytics_router, "now_local", lambda tz=None: sunday_night_local)

    subj = client.post(
        "/api/subjects",
        json={"name": "Heurix TZ", "context": "Trabajo", "tracking_mode": "work", "color": "#0ea5e9", "weekly_goal_hours": 5},
    ).json()
    client.post(
        "/api/sessions",
        json={
            "subject_id": subj["id"],
            "session_date": "2026-12-13",
            "start_time": "19:30",
            "end_time": "20:15",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
        },
    )

    summary = client.get("/api/analytics/summary").json()
    assert summary["kpis"]["weekly_consistency"]["active_days_this_week"] == 1


def test_subject_tracking_mode_invariant_applied_counts_and_analytics_tag_filter(
    client: TestClient,
) -> None:
    study_subj = client.post(
        "/api/subjects",
        json={"name": "Algoritmos", "context": "Escuela", "tracking_mode": "study", "color": "#4f46e5", "weekly_goal_hours": 6},
    ).json()
    work_subj = client.post(
        "/api/subjects",
        json={"name": "Proyecto Web", "context": "Trabajo", "tracking_mode": "work", "color": "#0ea5e9", "weekly_goal_hours": 8},
    ).json()

    # Con 0 sesiones, cambiar tracking_mode está permitido
    toggle_ok = client.put(f"/api/subjects/{study_subj['id']}", json={"tracking_mode": "work"})
    assert toggle_ok.status_code == 200
    assert toggle_ok.json()["tracking_mode"] == "work"
    assert client.put(f"/api/subjects/{study_subj['id']}", json={"tracking_mode": "study"}).status_code == 200

    t_dp = client.post("/api/topics", json={"subject_id": study_subj["id"], "name": "Programación Dinámica"}).json()
    t_graphs = client.post("/api/topics", json={"subject_id": study_subj["id"], "name": "Flujo Máximo"}).json()
    t_work = client.post("/api/topics", json={"subject_id": work_subj["id"], "name": "Deploy Prod"}).json()

    # Sesión 1 en Algoritmos (t_dp) con tag #dp
    s_dp = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": t_dp["id"],
            "session_date": "2026-11-10",
            "start_time": "09:00",
            "end_time": "09:50",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
            "tags": ["dp"],
        },
    ).json()

    # Sesión 2 en Algoritmos (t_graphs) con tag #grafos
    s_graphs = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": t_graphs["id"],
            "session_date": "2026-11-11",
            "start_time": "10:00",
            "end_time": "10:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["generativa_elaborativa"],
            "medium": "screen_only",
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
            "tags": ["grafos"],
        },
    ).json()

    # Con sesiones existentes, cambiar tracking_mode -> 409 Conflict
    blocked_switch = client.put(f"/api/subjects/{study_subj['id']}", json={"tracking_mode": "work"})
    assert blocked_switch.status_code == 409

    # Sesión de trabajo aplicando tanto un tema de Estudio (t_dp) como un hito de Trabajo (t_work)
    client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-11-12",
            "start_time": "15:00",
            "end_time": "16:00",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
            "applied_topic_ids": [t_dp["id"], t_work["id"]],
        },
    )

    # PUT /api/subjects/{id} conserva applied_sessions_count real (no 0)
    renamed = client.put(f"/api/subjects/{study_subj['id']}", json={"name": "Algoritmos II"})
    assert renamed.status_code == 200
    topics_by_id = {t["id"]: t for t in renamed.json()["topics"]}
    assert topics_by_id[t_dp["id"]]["applied_sessions_count"] == 1

    # Analítica global suma +40 de transferencia SOLO por t_dp (no por t_work)
    full_summary = client.get("/api/analytics/summary").json()
    expected_mastery = s_dp["mastery_xp_earned"] + s_graphs["mastery_xp_earned"] + 40
    assert full_summary["kpis"]["total_mastery_xp"] == expected_mastery

    # Filtro #tag también acota optimal_review_map
    dp_summary = client.get("/api/analytics/summary", params={"tag": "dp"}).json()
    assert [item["topic_id"] for item in dp_summary["optimal_review_map"]] == [t_dp["id"]]
    missing_tag_summary = client.get("/api/analytics/summary", params={"tag": "inexistente"}).json()
    assert missing_tag_summary["optimal_review_map"] == []


# ---------------------------------------------------------------------------
# Paginación de sesiones y consistencia/idempotencia de seed.py (HU-009)
# ---------------------------------------------------------------------------


def test_sessions_pagination_limit_and_offset(client: TestClient) -> None:
    proj = client.post(
        "/api/subjects",
        json={
            "name": "Heurix Backend",
            "context": "Trabajo",
            "tracking_mode": "work",
            "color": "#0ea5e9",
            "weekly_goal_hours": 8,
        },
    ).json()

    created_ids: list[int] = []
    for day_offset in range(5):
        res = client.post(
            "/api/sessions",
            json={
                "subject_id": proj["id"],
                "session_date": f"2026-12-0{day_offset + 1}",
                "start_time": "09:00",
                "end_time": "09:30",
                "timer_mode": "pomodoro",
                "energy_level": 4,
                "activities": ["programacion"],
                "ai_delegation_level": 1,
                "perceived_effort": "fluida",
            },
        )
        assert res.status_code == 201
        created_ids.append(res.json()["id"])

    # Orden descendente por fecha: del día 5 al día 1
    expected_desc = list(reversed(created_ids))

    all_rows = client.get("/api/sessions").json()
    assert [row["id"] for row in all_rows] == expected_desc

    page1 = client.get("/api/sessions", params={"limit": 2, "offset": 0}).json()
    page2 = client.get("/api/sessions", params={"limit": 2, "offset": 2}).json()
    page3 = client.get("/api/sessions", params={"limit": 2, "offset": 4}).json()

    assert [row["id"] for row in page1] == expected_desc[0:2]
    assert [row["id"] for row in page2] == expected_desc[2:4]
    assert [row["id"] for row in page3] == expected_desc[4:5]

    # Límites inválidos -> 422
    assert client.get("/api/sessions", params={"limit": 0}).status_code == 422
    assert client.get("/api/sessions", params={"offset": -1}).status_code == 422


def test_seed_database_idempotency_and_dsr_consistency(
    client: TestClient,
    db_session: Session,
) -> None:
    from app.seed import seed_database

    assert seed_database(db_session) is True

    subjects_after_first = client.get("/api/subjects").json()
    topics_after_first = client.get("/api/topics").json()
    sessions_after_first = client.get("/api/sessions").json()
    tags_after_first = client.get("/api/tags").json()

    assert len(subjects_after_first) > 0
    assert len(topics_after_first) > 0
    assert len(sessions_after_first) > 0
    assert len(tags_after_first) > 0

    # Temas de estudio con sesiones acumulan DSR/XP; hitos de trabajo nunca alteran DSR
    study_topics = [t for t in topics_after_first if t["subject_tracking_mode"] == "study"]
    work_topics = [t for t in topics_after_first if t["subject_tracking_mode"] == "work"]
    assert any(t["review_count"] > 0 and t["mastery_xp"] > 0 for t in study_topics)
    assert all(t["review_count"] == 0 and t["mastery_xp"] == 0 for t in work_topics)

    # Analítica responde 200 y consistente sobre todo el seed
    summary = client.get("/api/analytics/summary")
    assert summary.status_code == 200
    assert summary.json()["kpis"]["total_sessions"] == len(sessions_after_first)

    # Segunda ejecución es estrictamente idempotente
    assert seed_database(db_session) is False
    assert len(client.get("/api/sessions").json()) == len(sessions_after_first)
    assert len(client.get("/api/subjects").json()) == len(subjects_after_first)


# ---------------------------------------------------------------------------
# Frontend modular, offline real sin CDNs, CSS limpio e insights en backend (HU-014)
# ---------------------------------------------------------------------------


def test_analytics_insights_computed_in_backend(
    client: TestClient,
    db_session: Session,
) -> None:
    from app.seed import seed_database

    assert seed_database(db_session) is True

    summary = client.get("/api/analytics/summary").json()
    insights = summary["insights"]
    assert insights["circadian_peak"] is not None
    assert insights["ai_latest_week"] is not None
    assert insights["layers_latest_week"] is not None
    assert insights["work_fragmentation_summary"] is not None
    assert insights["work_fragmentation_summary"]["total_n"] > 0
    assert insights["work_saturation_summary"] is not None


def test_frontend_offline_assets_modular_js_and_clean_css(client: TestClient) -> None:
    home = client.get("/")
    assert home.status_code == 200
    html = home.text
    assert "cdn.tailwindcss.com" not in html
    assert "cdn.jsdelivr.net" not in html
    assert "fonts.googleapis.com" not in html
    assert "?v=" not in html
    assert "/static/css/tailwind.generated.css" in html
    assert "/static/vendor/chart.umd.min.js" in html
    assert 'id="timer-break-btn"' in html
    assert 'id="sess-break-minutes"' in html
    assert 'id="sess-paused-minutes"' in html
    assert 'id="today-pulse-bar"' in html
    assert 'id="sessions-summary-strip"' in html
    assert 'id="prev-continuity"' in html

    # Activos locales offline servidos correctamente
    tw = client.get("/static/css/tailwind.generated.css")
    assert tw.status_code == 200
    assert len(tw.text) > 1000

    chart_js = client.get("/static/vendor/chart.umd.min.js")
    assert chart_js.status_code == 200
    assert len(chart_js.content) > 50_000

    styles = client.get("/static/css/styles.css")
    assert styles.status_code == 200
    assert "!important" not in styles.text
    assert ".hx-badge-work" in styles.text
    for theme_code in (
        "nord_frost",
        "gruvbox_amber",
        "catppuccin_mocha",
        "paper_daylight",
        "obsidian_emerald",
    ):
        assert f'data-theme="{theme_code}"' in styles.text

    # Módulos ES divididos servidos sin 404 y sin querystrings ?v=
    for module_name in (
        "api.js",
        "theme.js",
        "gamification.js",
        "timer.js",
        "charts.js",
        "state.js",
        "dashboard.js",
        "sessions-view.js",
        "catalog-view.js",
        "modals.js",
        "app.js",
    ):
        res = client.get(f"/static/js/{module_name}")
        assert res.status_code == 200, f"Faltó módulo {module_name}"
        assert "?v=" not in res.text


# ---------------------------------------------------------------------------
# Deuda cognitiva e intención de IA en Estudio (HU-008)
# ---------------------------------------------------------------------------


def test_cognitive_debt_dimensions_study_analytics_csv_and_work_isolation(
    client: TestClient,
) -> None:
    study_subj = client.post(
        "/api/subjects",
        json={
            "name": "Compiladores",
            "context": "Escuela",
            "tracking_mode": "study",
            "color": "#6366f1",
            "weekly_goal_hours": 5,
        },
    ).json()
    work_subj = client.post(
        "/api/subjects",
        json={
            "name": "Heurix v1.2",
            "context": "Trabajo",
            "tracking_mode": "work",
            "color": "#38bdf8",
            "weekly_goal_hours": 8,
        },
    ).json()
    topic = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Analizador LR(1)"},
    ).json()

    # Sesión 1 (Estudio, IA=0, extraccion_esforzada) -> auto-infiere ai_design_mode=sin_ia, deuda=0
    s_clean = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic["id"],
            "session_date": "2026-12-01",
            "start_time": "09:00",
            "end_time": "09:50",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "processing_modality": "extraccion_esforzada",
            "perceived_effort": "retadora",
        },
    )
    assert s_clean.status_code == 201
    s1 = s_clean.json()
    assert s1["ai_design_mode"] == "sin_ia"
    assert s1["processing_modality"] == "extraccion_esforzada"
    assert s1["cognitive_debt_score"] == 0
    assert s1["cognitive_debt_risk"] == "baja"
    assert s1["intention_processing_gap"] is False

    # Sesión 2 (Estudio, IA=2 tutor_andamiaje pero copia_pasiva) -> brecha True, deuda 95, XP intacta
    s_gap_res = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic["id"],
            "session_date": "2026-12-03",
            "start_time": "10:00",
            "end_time": "10:30",
            "timer_mode": "pomodoro",
            "energy_level": 3,
            "delayed_recall_check": "effortful_ok",
            "activities": ["ejemplos_resueltos"],
            "medium": "screen_only",
            "ai_delegation_level": 2,
            "ai_design_mode": "tutor_andamiaje",
            "processing_modality": "copia_pasiva",
            "perceived_effort": "fluida",
        },
    )
    assert s_gap_res.status_code == 201
    s2 = s_gap_res.json()
    assert s2["ai_design_mode"] == "tutor_andamiaje"
    assert s2["cognitive_debt_score"] == 95
    assert s2["cognitive_debt_risk"] == "alta"
    assert s2["intention_processing_gap"] is True
    xp_with_debt = (s2["avatar_xp_earned"], s2["mastery_xp_earned"])

    # Editar modalidad a extraccion_esforzada -> cambia deuda a 0 sin alterar XP (Honestidad Protegida)
    edited_ok = client.put(
        f"/api/sessions/{s2['id']}",
        json={"processing_modality": "extraccion_esforzada"},
    ).json()
    assert edited_ok["cognitive_debt_score"] == 0
    assert edited_ok["intention_processing_gap"] is False
    assert (edited_ok["avatar_xp_earned"], edited_ok["mastery_xp_earned"]) == xp_with_debt

    # Restaurar copia_pasiva para verificar agregación analítica
    client.put(f"/api/sessions/{s2['id']}", json={"processing_modality": "copia_pasiva"})

    # Sesión de Trabajo ignora dimensiones cognitivas de Estudio (aislamiento total)
    s_work = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-12-03",
            "start_time": "15:00",
            "end_time": "16:00",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 2,
            "ai_design_mode": "co_disenador",
            "processing_modality": "copia_pasiva",
            "perceived_effort": "fluida",
        },
    )
    assert s_work.status_code == 201
    sw = s_work.json()
    assert sw["ai_design_mode"] is None
    assert sw["processing_modality"] is None
    assert sw["cognitive_debt_score"] is None
    assert sw["intention_processing_gap"] is False

    # Analítica Estudio/Global agrega deuda cognitiva e insight de brecha
    summary = client.get("/api/analytics/summary").json()
    debt_sum = summary["cognitive_debt_summary"]
    assert debt_sum["n_evaluated"] == 2
    assert debt_sum["overall_avg_debt_score"] == 47.5
    assert debt_sum["overall_gap_rate_pct"] == 50.0
    by_mode = {row["ai_design_mode"]: row for row in debt_sum["by_ai_design_mode"]}
    assert by_mode["sin_ia"]["extraccion_pct"] == 100.0
    assert by_mode["tutor_andamiaje"]["copia_pasiva_pct"] == 100.0
    assert by_mode["tutor_andamiaje"]["intention_gap_rate_pct"] == 100.0

    hl = summary["insights"]["cognitive_debt_highlight"]
    assert hl is not None
    assert hl["highest_gap_mode"] == "tutor_andamiaje"
    assert hl["best_extraction_mode"] == "sin_ia"
    assert hl["is_initial_sample"] is True

    # Filtro Trabajo no mezcla deuda cognitiva
    work_summary = client.get("/api/analytics/summary", params={"tracking_mode": "work"}).json()
    assert work_summary["cognitive_debt_summary"]["n_evaluated"] == 0
    assert work_summary["insights"]["cognitive_debt_highlight"] is None

    # CSV incluye las nuevas columnas cognitivas
    csv_text = client.get("/api/sessions/export/csv").content.decode("utf-8-sig")
    assert "modo_diseno_ia,modalidad_procesamiento,deuda_cognitiva_score" in csv_text
    assert "tutor_andamiaje,copia_pasiva,95" in csv_text


# ---------------------------------------------------------------------------
# Pausas (Descanso vs. Pausa), cierre real y energía post-sesión en Estudio (HU-015)
# ---------------------------------------------------------------------------


def test_pauses_actual_end_time_study_post_energy_and_csv(client: TestClient) -> None:
    import csv
    import io

    study_subj = client.post(
        "/api/subjects",
        json={
            "name": "Sistemas Operativos",
            "context": "Escuela",
            "tracking_mode": "study",
            "color": "#6366f1",
            "weekly_goal_hours": 6,
        },
    ).json()
    topic = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Planificación CPU"},
    ).json()

    # Sesión 1: captura manual sin pausas medidas -> NULL en BD/API, con energía final en Estudio
    res_manual = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic["id"],
            "session_date": "2026-12-05",
            "start_time": "09:00",
            "end_time": "09:50",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 4,
            "post_energy_level": 3,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert res_manual.status_code == 201
    s_manual = res_manual.json()
    assert s_manual["duration_minutes"] == 50
    assert s_manual["actual_end_time"] is None
    assert s_manual["break_minutes"] is None
    assert s_manual["paused_minutes"] is None
    assert s_manual["focus_efficiency_pct"] is None
    assert s_manual["post_energy_level"] == 3
    assert s_manual["energy_delta"] == -1

    # Sesión 2: captura desde cronómetro con descansos, pausas y cierre real
    res_timer = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic["id"],
            "session_date": "2026-12-06",
            "start_time": "10:00",
            "end_time": "10:50",
            "actual_end_time": "11:02",
            "timer_mode": "pomodoro_to_flow",
            "breaks_taken": 1,
            "break_minutes": 7,
            "paused_minutes": 5,
            "interruptions_count": 1,
            "energy_level": 4,
            "post_energy_level": 5,
            "delayed_recall_check": "good",
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
        },
    )
    assert res_timer.status_code == 201
    s_timer = res_timer.json()
    assert s_timer["duration_minutes"] == 50
    assert s_timer["actual_end_time"] == "11:02:00"
    assert s_timer["breaks_taken"] == 1
    assert s_timer["break_minutes"] == 7
    assert s_timer["paused_minutes"] == 5
    assert s_timer["focus_efficiency_pct"] == 80.6
    assert s_timer["post_energy_level"] == 5
    assert s_timer["energy_delta"] == 1

    # Honestidad Protegida: XP y monedas dependen estrictamente del foco neto (50 min)
    xp_before_edit = (
        s_timer["avatar_xp_earned"],
        s_timer["mastery_xp_earned"],
        s_timer["gamification_delta"]["coins_delta"],
    )

    # Editar break_minutes sin enviar actual_end_time -> mantiene 50 min netos, recalcula actual_end_time y conserva XP
    res_edit = client.put(
        f"/api/sessions/{s_timer['id']}",
        json={"break_minutes": 10},
    )
    assert res_edit.status_code == 200
    s_edited = res_edit.json()
    assert s_edited["duration_minutes"] == 50
    assert s_edited["break_minutes"] == 10
    assert s_edited["paused_minutes"] == 5
    assert s_edited["actual_end_time"] == "11:05:00"
    assert s_edited["focus_efficiency_pct"] == 76.9
    assert s_edited["avatar_xp_earned"] == xp_before_edit[0]
    assert s_edited["mastery_xp_earned"] == xp_before_edit[1]
    assert s_edited["gamification_delta"]["coins_delta"] == 0

    # Validación: minutos negativos rechazados con 422
    bad_neg = client.put(f"/api/sessions/{s_timer['id']}", json={"paused_minutes": -1})
    assert bad_neg.status_code == 422

    # Analítica incluye ΔE de sesiones en modo Estudio ((-1 + 1) / 2 = 0.0)
    summary = client.get("/api/analytics/summary", params={"tracking_mode": "study"}).json()
    assert summary["kpis"]["avg_energy_delta"] == 0.0

    # Exportación CSV incluye columnas nuevas sin falsos ceros en la sesión manual
    csv_raw = client.get("/api/sessions/export/csv").content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(csv_raw)))
    by_id = {int(row["id"]): row for row in rows}
    assert {"hora_fin_real", "min_descanso", "min_pausa", "ratio_foco_pct"}.issubset(
        rows[0].keys()
    )

    manual_row = by_id[s_manual["id"]]
    assert manual_row["hora_fin_real"] == ""
    assert manual_row["min_descanso"] == ""
    assert manual_row["min_pausa"] == ""
    assert manual_row["ratio_foco_pct"] == ""
    assert manual_row["energia_final"] == "3"

    timer_row = by_id[s_timer["id"]]
    assert timer_row["duracion_min"] == "50"
    assert timer_row["hora_fin_real"] == "11:05"
    assert timer_row["min_descanso"] == "10"
    assert timer_row["min_pausa"] == "5"
    assert timer_row["ratio_foco_pct"] == "76.9"
    assert timer_row["energia_final"] == "5"


# ---------------------------------------------------------------------------
# Línea de tiempo pause_events, Ciclos 3:1, equidad y resúmenes (HU-017)
# ---------------------------------------------------------------------------


def test_hu017_pause_events_cycles_equity_recalculation_today_pulse_and_summary(
    client: TestClient,
) -> None:
    import csv
    import io

    from app.time_utils import today_local

    study_subj = client.post(
        "/api/subjects",
        json={
            "name": "Teoría de la Computación",
            "context": "Escuela",
            "tracking_mode": "study",
            "color": "#7aa2f7",
            "weekly_goal_hours": 6,
        },
    ).json()
    study_topic = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Autómatas Finitos"},
    ).json()
    work_subj = client.post(
        "/api/subjects",
        json={
            "name": "Heurix v2.0.2",
            "context": "Trabajo",
            "tracking_mode": "work",
            "color": "#73daca",
            "weekly_goal_hours": 8,
        },
    ).json()

    today_iso = today_local().isoformat()

    # 1. Sesión manual en fecha pasada (sin pause_events) -> NULL en API y CSV
    manual_res = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": study_topic["id"],
            "session_date": "2026-11-20",
            "start_time": "09:00",
            "end_time": "09:50",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["ejecucion_construccion"],
            "medium": "screen_only",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert manual_res.status_code == 201
    s_manual = manual_res.json()
    assert s_manual["pause_events"] is None
    assert s_manual["longest_focus_streak_minutes"] is None
    assert s_manual["sustained_cycles_count"] == 0
    assert s_manual["has_flow_immersion"] is True
    # Equidad en Cronómetro Libre (50m en Estudio -> 50 base + 15 Flow = 65 XP Avatar)
    assert s_manual["avatar_xp_earned"] == 65

    # 2. Hoy - Sesión 1 (Estudio, Cronómetro Libre, 25m con pausa de 5m -> cierre real 09:30)
    s1_res = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": study_topic["id"],
            "session_date": today_iso,
            "start_time": "09:00",
            "end_time": "09:25",
            "actual_end_time": "09:30",
            "timer_mode": "free_stopwatch",
            "breaks_taken": 0,
            "break_minutes": 0,
            "paused_minutes": 5,
            "pause_events": [{"type": "pause", "at_net_min": 10, "duration_sec": 300}],
            "interruptions_count": 1,
            "energy_level": 4,
            "activities": ["ejecucion_construccion"],
            "medium": "screen_only",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert s1_res.status_code == 201
    s1 = s1_res.json()
    assert s1["longest_focus_streak_minutes"] == 15
    assert s1["sustained_cycles_count"] == 0
    assert s1["avatar_xp_earned"] == 25  # Sesión aislada conserva base intacta
    assert s1["gamification_delta"]["coins_delta"] == 10  # 25 min * 0.4

    # 3. Preview de Sesión 2 hoy (Trabajo, 09:35..10:00, separada por 5m) NO infiere ciclo inter-sesión (HU-025)
    prev_s2 = client.post(
        "/api/sessions/preview",
        json={
            "subject_id": work_subj["id"],
            "session_date": today_iso,
            "start_time": "09:35",
            "end_time": "10:00",
            "actual_end_time": "10:00",
            "timer_mode": "free_stopwatch",
            "pause_events": [],
            "activities": ["programacion"],
            "ai_delegation_level": 1,
        },
    )
    assert prev_s2.status_code == 200
    prev_body = prev_s2.json()
    assert prev_body["sustained_cycles_count"] == 0
    assert prev_body["longest_focus_streak_minutes"] == 25
    assert prev_body["continuity_bonuses_awarded"] == 0
    assert prev_body["avatar_xp_earned"] == 25  # Sin encadenamiento inter-sesión

    # 3b. Preview de sesión intra-sesión con 2 bloques (25m + 5m Descanso + 25m) -> 2 bloques encadenados (+15 XP)
    prev_intra = client.post(
        "/api/sessions/preview",
        json={
            "subject_id": work_subj["id"],
            "session_date": today_iso,
            "start_time": "14:00",
            "end_time": "14:50",
            "actual_end_time": "14:55",
            "timer_mode": "free_stopwatch",
            "pause_events": [{"type": "break", "at_net_min": 25, "duration_sec": 300}],
            "activities": ["programacion"],
            "ai_delegation_level": 0,
        },
    )
    assert prev_intra.status_code == 200
    assert prev_intra.json()["sustained_cycles_count"] == 2
    assert prev_intra.json()["continuity_bonuses_awarded"] == 1
    assert prev_intra.json()["avatar_xp_earned"] == 65

    # 4. Crear Sesión 2 hoy (Trabajo, Libre, 25m aislada sin Descanso) -> 0 bloques encadenados, monedas estrictas por foco neto
    s2_res = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": today_iso,
            "start_time": "09:35",
            "end_time": "10:00",
            "actual_end_time": "10:00",
            "timer_mode": "free_stopwatch",
            "breaks_taken": 0,
            "break_minutes": 0,
            "paused_minutes": 0,
            "pause_events": [],
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
        },
    )
    assert s2_res.status_code == 201
    s2 = s2_res.json()
    assert s2["inter_session_cycle"] is False
    assert s2["sustained_cycles_count"] == 0
    assert s2["longest_focus_streak_minutes"] == 25
    assert s2["avatar_xp_earned"] == 25
    # 50 min netos hoy -> 20 monedas totales (delta +10)
    assert s2["gamification_delta"]["coins_delta"] == 10

    # 5. Hoy - Sesión 3 (Trabajo, 14:00..14:50 con break intra-sesión 5m al min 25) -> 2 bloques encadenados (+15 XP)
    s3_res = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": today_iso,
            "start_time": "14:00",
            "end_time": "14:50",
            "actual_end_time": "14:55",
            "timer_mode": "free_stopwatch",
            "breaks_taken": 1,
            "break_minutes": 5,
            "paused_minutes": 0,
            "pause_events": [{"type": "break", "at_net_min": 25, "duration_sec": 300}],
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
        },
    )
    assert s3_res.status_code == 201
    s3 = s3_res.json()
    assert s3["inter_session_cycle"] is False
    assert s3["sustained_cycles_count"] == 2
    assert s3["longest_focus_streak_minutes"] == 25
    assert s3["avatar_xp_earned"] == 65  # 50 base + 15 por retorno tras Descanso válido

    # PUT omitiendo `pause_events` conserva la línea de tiempo intacta
    s3_note_edit = client.put(f"/api/sessions/{s3['id']}", json={"notes": "Nota actualizada"})
    assert s3_note_edit.status_code == 200
    assert s3_note_edit.json()["pause_events"] == [
        {"type": "break", "at_net_min": 25, "duration_sec": 300}
    ]

    # Validación de pause_events negativos -> 422
    assert (
        client.put(
            f"/api/sessions/{s3['id']}",
            json={"pause_events": [{"type": "break", "at_net_min": -1, "duration_sec": 300}]},
        ).status_code
        == 422
    )

    # 6. Pulso compacto de "Hoy" en /api/analytics/summary (global de hoy incluso con filtro histórico)
    analytics = client.get(
        "/api/analytics/summary",
        params={"date_from": "2026-11-01", "date_to": "2026-11-30"},
    ).json()
    pulse = analytics["today_pulse"]
    assert pulse["date"] == today_iso
    assert pulse["sessions_count"] == 3
    assert pulse["sustained_cycles_count"] == 2
    assert pulse["net_minutes"] == 100  # 25 + 25 + 50
    assert pulse["longest_focus_streak_minutes"] == 25
    assert pulse["continuity_bonuses_used"] == 1
    assert pulse["continuity_bonuses_cap"] == 4

    # 7. Tira resumen filtrable GET /api/sessions/summary
    summary_all = client.get("/api/sessions/summary").json()
    assert summary_all["total_sessions"] == 4
    assert summary_all["total_net_minutes"] == 150
    assert summary_all["sustained_cycles_total"] == 2
    assert summary_all["avg_duration_minutes"] == 37.5
    # Solo 3 sesiones tienen pause_events (15, 25, 25 -> prom 21.7)
    assert summary_all["longest_focus_streak_sample_count"] == 3
    assert summary_all["avg_longest_focus_streak_minutes"] == 21.7
    # Solo 3 sesiones tienen medición de pausas (83.3%, 100.0%, 90.9% -> prom 91.4%)
    assert summary_all["focus_efficiency_sample_count"] == 3
    assert summary_all["avg_focus_efficiency_pct"] == 91.4

    # Filtrado solo a sesiones históricas manuales -> promedios de timeline/pausas son None
    summary_manual = client.get(
        "/api/sessions/summary",
        params={"date_from": "2026-11-01", "date_to": "2026-11-30"},
    ).json()
    assert summary_manual["total_sessions"] == 1
    assert summary_manual["sustained_cycles_total"] == 0
    assert summary_manual["avg_longest_focus_streak_minutes"] is None
    assert summary_manual["avg_focus_efficiency_pct"] is None

    # 8. Exportación CSV incluye nuevas columnas sin fabricar datos en la sesión manual
    csv_raw = client.get("/api/sessions/export/csv").content.decode("utf-8-sig")
    rows = list(csv.DictReader(io.StringIO(csv_raw)))
    by_id = {int(row["id"]): row for row in rows}
    assert {"tramo_continuo_max_min", "bloques_encadenados"}.issubset(rows[0].keys())
    assert by_id[s_manual["id"]]["tramo_continuo_max_min"] == ""
    assert by_id[s_manual["id"]]["bloques_encadenados"] == "0"
    assert by_id[s2["id"]]["tramo_continuo_max_min"] == "25"
    assert by_id[s2["id"]]["bloques_encadenados"] == "0"
    assert by_id[s3["id"]]["bloques_encadenados"] == "2"

    # 9. Recálculo determinista: al editar S3 extendiendo el break a 15m (> 8m para 25m), pierde bloques encadenados y +15 XP
    s3_long_break = client.put(
        f"/api/sessions/{s3['id']}",
        json={"pause_events": [{"type": "break", "at_net_min": 25, "duration_sec": 900}]},
    ).json()
    assert s3_long_break["sustained_cycles_count"] == 0
    assert s3_long_break["avatar_xp_earned"] == 50

    # Restaurar S3 con 2 descansos válidos (3 bloques de 25m = 75m) -> 3 bloques encadenados y +30 XP (105 XP)
    s3_three_blocks = client.put(
        f"/api/sessions/{s3['id']}",
        json={
            "start_time": "14:00",
            "end_time": "15:15",
            "actual_end_time": "15:25",
            "pause_events": [
                {"type": "break", "at_net_min": 25, "duration_sec": 300},
                {"type": "break", "at_net_min": 50, "duration_sec": 300},
            ],
        },
    ).json()
    assert s3_three_blocks["sustained_cycles_count"] == 3
    assert s3_three_blocks["avatar_xp_earned"] == 105  # 75 base + 2*15 retornos


# ---------------------------------------------------------------------------
# Precisión de clasificación diaria: Bloque Profundo y franja por punto medio (HU-018)
# ---------------------------------------------------------------------------


def test_hu018_work_block_precision_and_midpoint_time_slot(client: TestClient) -> None:
    work_subj = client.post(
        "/api/subjects",
        json={
            "name": "Heurix Core",
            "context": "Proyecto Personal",
            "tracking_mode": "work",
            "weekly_goal_hours": 10,
        },
    ).json()

    # 1. Bloque 80m con 1 pausa de 2m al min 10 (tramo máx. 70m, pausa 2.4%) -> Profundo en preview y POST
    preview_deep = client.post(
        "/api/sessions/preview",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-12-10",
            "start_time": "09:00",
            "end_time": "10:20",
            "actual_end_time": "10:22",
            "timer_mode": "free_stopwatch",
            "break_minutes": 0,
            "paused_minutes": 2,
            "pause_events": [{"type": "pause", "at_net_min": 10, "duration_sec": 120}],
            "interruptions_count": 1,
            "activities": ["programacion"],
            "ai_delegation_level": 1,
        },
    )
    assert preview_deep.status_code == 200
    assert preview_deep.json()["work_block_type"] == "profundo"
    assert preview_deep.json()["progress_layer"] == "trabajo_profundo"
    assert preview_deep.json()["time_slot"] == "Mañana"

    created_deep = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-12-10",
            "start_time": "09:00",
            "end_time": "10:20",
            "actual_end_time": "10:22",
            "timer_mode": "free_stopwatch",
            "break_minutes": 0,
            "paused_minutes": 2,
            "pause_events": [{"type": "pause", "at_net_min": 10, "duration_sec": 120}],
            "interruptions_count": 1,
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
        },
    )
    assert created_deep.status_code == 201
    assert created_deep.json()["work_block_type"] == "profundo"
    assert created_deep.json()["progress_layer"] == "trabajo_profundo"
    assert created_deep.json()["longest_focus_streak_minutes"] == 70

    # 2. Pausas involuntarias >= 40% (30m neto + 20m pausa = 40.0%) -> Fragmentado pese a tramo 25m
    preview_frag = client.post(
        "/api/sessions/preview",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-12-10",
            "start_time": "11:00",
            "end_time": "11:30",
            "actual_end_time": "11:50",
            "timer_mode": "free_stopwatch",
            "break_minutes": 0,
            "paused_minutes": 20,
            "pause_events": [{"type": "pause", "at_net_min": 5, "duration_sec": 1200}],
            "interruptions_count": 1,
            "activities": ["depuracion_bugfix"],
            "ai_delegation_level": 1,
        },
    )
    assert preview_frag.status_code == 200
    assert preview_frag.json()["work_block_type"] == "fragmentado"

    created_frag = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-12-10",
            "start_time": "11:00",
            "end_time": "11:30",
            "actual_end_time": "11:50",
            "timer_mode": "free_stopwatch",
            "break_minutes": 0,
            "paused_minutes": 20,
            "pause_events": [{"type": "pause", "at_net_min": 5, "duration_sec": 1200}],
            "interruptions_count": 1,
            "energy_level": 3,
            "activities": ["depuracion_bugfix"],
            "ai_delegation_level": 1,
            "perceived_effort": "pesada",
        },
    )
    assert created_frag.status_code == 201
    assert created_frag.json()["work_block_type"] == "fragmentado"

    # 3. Sesión manual (sin pause_events) de 50m con 1 interrupción -> Profundo
    manual_deep = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-12-10",
            "start_time": "14:00",
            "end_time": "14:50",
            "timer_mode": "free_stopwatch",
            "interruptions_count": 1,
            "energy_level": 4,
            "activities": ["diseno_planeacion"],
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
        },
    )
    assert manual_deep.status_code == 201
    assert manual_deep.json()["work_block_type"] == "profundo"

    # 4. Cruce de medianoche (23:58 -> 01:28, punto medio 00:43 -> Madrugada) conservando session_date
    midnight_res = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-12-11",
            "start_time": "23:58",
            "end_time": "01:28",
            "timer_mode": "free_stopwatch",
            "interruptions_count": 0,
            "energy_level": 3,
            "activities": ["programacion"],
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
        },
    )
    assert midnight_res.status_code == 201
    midnight_data = midnight_res.json()
    assert midnight_data["session_date"] == "2026-12-11"
    assert midnight_data["duration_minutes"] == 90
    assert midnight_data["time_slot"] == "Madrugada"

    # 5. Punto medio basado en actual_end_time (11:30 -> 12:10 neto, cierre real 12:40 -> 12:05 Tarde)
    shifted_res = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "session_date": "2026-12-12",
            "start_time": "11:30",
            "end_time": "12:10",
            "actual_end_time": "12:40",
            "timer_mode": "free_stopwatch",
            "break_minutes": 30,
            "paused_minutes": 0,
            "interruptions_count": 0,
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
        },
    )
    assert shifted_res.status_code == 201
    shifted_id = shifted_res.json()["id"]
    assert shifted_res.json()["time_slot"] == "Tarde"

    # Al editar horario cruzando frontera 18:00 (17:30 -> 18:30 -> punto medio 18:00 -> Noche)
    edited_res = client.put(
        f"/api/sessions/{shifted_id}",
        json={"start_time": "17:30", "end_time": "18:30", "actual_end_time": "18:30"},
    )
    assert edited_res.status_code == 200
    assert edited_res.json()["time_slot"] == "Noche"


# ---------------------------------------------------------------------------
# Filtro de periodo y puente siguiente paso entre sesiones (HU-019)
# ---------------------------------------------------------------------------


def test_hu019_period_filter_and_latest_session_note(client: TestClient) -> None:
    study_subj = client.post(
        "/api/subjects",
        json={"name": "Álgebra Lineal", "context": "Escuela", "weekly_goal_hours": 5},
    ).json()
    topic_a = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Espacios vectoriales"},
    ).json()
    topic_empty = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Eigenvalores"},
    ).json()

    work_subj = client.post(
        "/api/subjects",
        json={
            "name": "Heurix Web",
            "context": "Proyecto Personal",
            "tracking_mode": "work",
            "weekly_goal_hours": 8,
        },
    ).json()
    work_task = client.post(
        "/api/topics",
        json={"subject_id": work_subj["id"], "name": "Dashboard v2.0.3"},
    ).json()

    today = date.today()
    d45 = (today - timedelta(days=45)).isoformat()
    d12 = (today - timedelta(days=12)).isoformat()
    d2 = (today - timedelta(days=2)).isoformat()
    d0 = today.isoformat()

    # Sesión antigua (45d) en Estudio con nota
    assert (
        client.post(
            "/api/sessions",
            json={
                "subject_id": study_subj["id"],
                "topic_id": topic_a["id"],
                "session_date": d45,
                "start_time": "09:00",
                "end_time": "09:30",
                "timer_mode": "pomodoro",
                "energy_level": 4,
                "activities": ["recuperacion_activa"],
                "medium": "paper_and_screen",
                "ai_delegation_level": 0,
                "perceived_effort": "retadora",
                "tags": ["algebra"],
                "notes": "Nota histórica inicial",
            },
        ).status_code
        == 201
    )

    # Sesión más reciente (12d) en Estudio con nota válida
    s_note_valid = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic_a["id"],
            "session_date": d12,
            "start_time": "10:00",
            "end_time": "10:40",
            "timer_mode": "pomodoro_to_flow",
            "energy_level": 4,
            "activities": ["generativa_elaborativa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
            "tags": ["algebra"],
            "notes": "  Terminar demostración del teorema 3  ",
        },
    ).json()

    # Sesión reciente (2d) con solo espacios en notes -> debe ignorarse al buscar última nota
    assert (
        client.post(
            "/api/sessions",
            json={
                "subject_id": study_subj["id"],
                "topic_id": topic_a["id"],
                "session_date": d2,
                "start_time": "11:00",
                "end_time": "11:25",
                "timer_mode": "pomodoro",
                "energy_level": 3,
                "activities": ["recuperacion_activa"],
                "medium": "screen_only",
                "ai_delegation_level": 0,
                "perceived_effort": "retadora",
                "tags": ["algebra"],
                "notes": "   ",
            },
        ).status_code
        == 201
    )

    # Sesión Trabajo con tarea (2d) y nota
    s_work_task = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "topic_id": work_task["id"],
            "session_date": d2,
            "start_time": "15:00",
            "end_time": "16:00",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["programacion"],
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
            "tags": ["frontend"],
            "notes": "Conectar filtro de periodo 7d/30d/90d",
        },
    ).json()

    # Sesión Trabajo sin tarea específica (hoy) con nota más reciente del proyecto
    s_work_proj = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj["id"],
            "topic_id": None,
            "session_date": d0,
            "start_time": "16:00",
            "end_time": "16:45",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["pruebas_revision"],
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
            "tags": ["frontend"],
            "notes": "Verificar pruebas de integración de HU-019",
        },
    ).json()

    # 1. Filtro de periodo 7 d / 30 d / Todo conviviendo con modo y #tag
    last_7_from = (today - timedelta(days=6)).isoformat()
    last_30_from = (today - timedelta(days=29)).isoformat()

    sum_all = client.get("/api/analytics/summary").json()
    assert sum_all["kpis"]["total_sessions"] == 5

    sum_30d = client.get(
        "/api/analytics/summary",
        params={"date_from": last_30_from, "date_to": d0},
    ).json()
    assert sum_30d["kpis"]["total_sessions"] == 4

    sum_7d = client.get(
        "/api/analytics/summary",
        params={"date_from": last_7_from, "date_to": d0},
    ).json()
    assert sum_7d["kpis"]["total_sessions"] == 3

    sum_7d_work_tag = client.get(
        "/api/analytics/summary",
        params={
            "date_from": last_7_from,
            "date_to": d0,
            "tracking_mode": "work",
            "tag": "frontend",
        },
    ).json()
    assert sum_7d_work_tag["kpis"]["total_sessions"] == 2

    sum_30d_study_tag = client.get(
        "/api/analytics/summary",
        params={
            "date_from": last_30_from,
            "date_to": d0,
            "tracking_mode": "study",
            "tag": "algebra",
        },
    ).json()
    assert sum_30d_study_tag["kpis"]["total_sessions"] == 2

    # 2. Puente siguiente paso: GET /api/sessions/latest-note
    # Tema con nota válida previa e ignorando sesión posterior con solo espacios
    note_topic_a = client.get(
        "/api/sessions/latest-note",
        params={"subject_id": study_subj["id"], "topic_id": topic_a["id"]},
    )
    assert note_topic_a.status_code == 200
    body_a = note_topic_a.json()
    assert body_a["has_note"] is True
    assert body_a["session_id"] == s_note_valid["id"]
    assert body_a["session_date"] == d12
    assert body_a["notes"] == "Terminar demostración del teorema 3"

    # Tema sin notas -> degradación limpia sin error
    note_empty = client.get(
        "/api/sessions/latest-note",
        params={"subject_id": study_subj["id"], "topic_id": topic_empty["id"]},
    ).json()
    assert note_empty["has_note"] is False
    assert note_empty["notes"] is None

    # Tarea de Trabajo específica -> nota de esa tarea
    note_work_task = client.get(
        "/api/sessions/latest-note",
        params={"subject_id": work_subj["id"], "topic_id": work_task["id"]},
    ).json()
    assert note_work_task["has_note"] is True
    assert note_work_task["session_id"] == s_work_task["id"]
    assert note_work_task["notes"] == "Conectar filtro de periodo 7d/30d/90d"

    # Proyecto sin tarea seleccionada -> última nota no vacía del proyecto
    note_work_proj = client.get(
        "/api/sessions/latest-note",
        params={"subject_id": work_subj["id"]},
    ).json()
    assert note_work_proj["has_note"] is True
    assert note_work_proj["session_id"] == s_work_proj["id"]
    assert note_work_proj["session_date"] == d0
    assert note_work_proj["notes"] == "Verificar pruebas de integración de HU-019"


# ---------------------------------------------------------------------------
# Respaldo JSON completo con metadatos (HU-020)
# ---------------------------------------------------------------------------


def test_hu020_full_json_backup_export(client: TestClient) -> None:
    study_subj = client.post(
        "/api/subjects",
        json={"name": "Sistemas Operativos", "context": "Escuela", "weekly_goal_hours": 6},
    ).json()
    topic_a = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Planificación CPU"},
    ).json()
    topic_b = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Memoria Virtual"},
    ).json()

    created_sess = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic_b["id"],
            "session_date": date.today().isoformat(),
            "start_time": "09:00",
            "end_time": "09:50",
            "actual_end_time": "09:55",
            "timer_mode": "pomodoro_to_flow",
            "breaks_taken": 1,
            "break_minutes": 5,
            "paused_minutes": 0,
            "pause_events": [{"type": "break", "at_net_min": 25, "duration_sec": 300}],
            "energy_level": 4,
            "post_energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "processing_modality": "extraccion_esforzada",
            "perceived_effort": "retadora",
            "applied_topic_ids": [topic_a["id"]],
            "tags": ["sistemas", "examen"],
            "notes": "Repasar paginación multinivel mañana",
        },
    )
    assert created_sess.status_code == 201
    sess_id = created_sess.json()["id"]

    res = client.get("/api/sessions/export/backup")
    assert res.status_code == 200
    assert "application/json" in res.headers["content-type"]
    assert "attachment;" in res.headers["content-disposition"]
    assert "heurix_backup_" in res.headers["content-disposition"]
    assert res.headers["content-disposition"].endswith('.json"')

    snapshot = res.json()
    expected_keys = {
        "metadata",
        "subjects",
        "topics",
        "sessions",
        "tags",
        "profile",
        "wallet",
        "inventory",
        "achievements",
    }
    assert expected_keys.issubset(snapshot.keys())

    meta = snapshot["metadata"]
    assert meta["app_name"] == "Heurix"
    assert meta["app_version"] == APP_VERSION
    assert meta["exported_at"]
    assert meta["exported_date"]
    assert meta["counts"]["subjects"] == 1
    assert meta["counts"]["topics"] == 2
    assert meta["counts"]["sessions"] == 1
    assert meta["counts"]["tags"] == 2

    assert snapshot["subjects"][0]["name"] == "Sistemas Operativos"
    assert {t["name"] for t in snapshot["topics"]} == {"Planificación CPU", "Memoria Virtual"}
    assert {t["slug"] for t in snapshot["tags"]} == {"sistemas", "examen"}

    exported_sess = snapshot["sessions"][0]
    assert exported_sess["id"] == sess_id
    assert exported_sess["notes"] == "Repasar paginación multinivel mañana"
    assert exported_sess["applied_topic_ids"] == [topic_a["id"]]
    assert exported_sess["tags"] == ["examen", "sistemas"]
    assert exported_sess["pause_events"] == [{"type": "break", "at_net_min": 25, "duration_sec": 300}]

    assert snapshot["profile"] is not None
    assert snapshot["profile"]["display_name"] == "Explorador"
    assert {"balances", "ledger"}.issubset(snapshot["wallet"].keys())
    assert any(b["currency_code"] == "coins" and b["balance"] > 0 for b in snapshot["wallet"]["balances"])
    assert len(snapshot["wallet"]["ledger"]) >= 1
    assert len(snapshot["inventory"]) >= 3
    assert isinstance(snapshot["achievements"], list)


# ---------------------------------------------------------------------------
# Exclusión de #etiqueta, renombrar/fusionar #tags y microcopy UX (HU-025)
# ---------------------------------------------------------------------------


def test_hu025_exclude_tag_filters_and_tag_rename_merge(client: TestClient) -> None:
    import csv
    import io

    study_subj = client.post(
        "/api/subjects",
        json={"name": "Cálculo II", "context": "Escuela", "weekly_goal_hours": 6},
    ).json()
    topic_clase_only = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Tema solo en clase"},
    ).json()
    topic_auto = client.post(
        "/api/topics",
        json={"subject_id": study_subj["id"], "name": "Derivadas parciales"},
    ).json()

    today_iso = date.today().isoformat()

    # S1: sesión con #clase (2h)
    s_clase = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic_clase_only["id"],
            "session_date": today_iso,
            "start_time": "08:00",
            "end_time": "10:00",
            "timer_mode": "free_stopwatch",
            "energy_level": 4,
            "activities": ["pasiva"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
            "tags": ["clase"],
        },
    ).json()

    # S2: sesión con #clases (sinónimo) y #clase en S1 para probar fusión sin duplicados
    s_clases_dup = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic_auto["id"],
            "session_date": today_iso,
            "start_time": "11:00",
            "end_time": "11:30",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
            "tags": ["clases", "udemy"],
        },
    ).json()

    # S3: sesión sin etiquetas (debe conservarse al excluir cualquier #tag)
    s_untagged = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj["id"],
            "topic_id": topic_auto["id"],
            "session_date": today_iso,
            "start_time": "15:00",
            "end_time": "15:40",
            "timer_mode": "pomodoro",
            "energy_level": 4,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "retadora",
            "tags": [],
        },
    ).json()

    # 1. Excluir #clase en /api/sessions, /api/sessions/summary, /api/sessions/export/csv y /api/analytics/summary
    sess_excl = client.get("/api/sessions", params={"exclude_tag": "#clase"}).json()
    assert {s["id"] for s in sess_excl} == {s_clases_dup["id"], s_untagged["id"]}

    sum_excl = client.get("/api/sessions/summary", params={"exclude_tag": "clase"}).json()
    assert sum_excl["total_sessions"] == 2
    assert sum_excl["total_net_minutes"] == 70  # 30 + 40

    csv_excl = client.get("/api/sessions/export/csv", params={"exclude_tag": "clase"}).content.decode(
        "utf-8-sig"
    )
    csv_ids = {int(row["id"]) for row in csv.DictReader(io.StringIO(csv_excl))}
    assert csv_ids == {s_clases_dup["id"], s_untagged["id"]}

    analytics_excl = client.get("/api/analytics/summary", params={"exclude_tag": "clase"}).json()
    assert analytics_excl["kpis"]["total_sessions"] == 2
    assert analytics_excl["kpis"]["total_hours"] == round(70 / 60.0, 2)
    review_topic_ids = {t["topic_id"] for t in analytics_excl["optimal_review_map"]}
    assert topic_auto["id"] in review_topic_ids
    assert topic_clase_only["id"] not in review_topic_ids

    # 2. Gestión de #tags: renombrar sin colisión, 409 en colisión sin merge, y fusión ACID con merge_if_exists=True
    tags_by_slug = {t["slug"]: t for t in client.get("/api/tags").json()}
    assert set(tags_by_slug.keys()) == {"clase", "clases", "udemy"}

    # Renombrar #udemy -> #curso con nuevo color
    renamed = client.put(
        f"/api/tags/{tags_by_slug['udemy']['id']}",
        json={"name": "#Curso", "color": "#9ece6a"},
    )
    assert renamed.status_code == 200
    renamed_body = renamed.json()
    assert renamed_body["slug"] == "curso"
    assert renamed_body["color"] == "#9ece6a"
    assert renamed_body["session_count"] == 1
    assert renamed_body["merged_into_existing"] is False

    # Colisión #clases -> #clase sin merge_if_exists -> 409
    conflict = client.put(
        f"/api/tags/{tags_by_slug['clases']['id']}",
        json={"name": "clase", "merge_if_exists": False},
    )
    assert conflict.status_code == 409

    # Añadir también #clase a s_clases_dup antes de fusionar para comprobar deduplicación ACID
    assert (
        client.put(
            f"/api/sessions/{s_clases_dup['id']}",
            json={"tags": ["clase", "clases", "curso"]},
        ).status_code
        == 200
    )

    # Fusionar #clases -> #clase con merge_if_exists=True
    merged = client.put(
        f"/api/tags/{tags_by_slug['clases']['id']}",
        json={"name": "clase", "merge_if_exists": True},
    )
    assert merged.status_code == 200
    merged_body = merged.json()
    assert merged_body["id"] == tags_by_slug["clase"]["id"]
    assert merged_body["slug"] == "clase"
    assert merged_body["session_count"] == 2  # s_clase + s_clases_dup (sin duplicado)
    assert merged_body["merged_into_existing"] is True

    remaining_slugs = {t["slug"] for t in client.get("/api/tags").json()}
    assert remaining_slugs == {"clase", "curso"}

    # Ahora excluir #clase deja únicamente s_untagged (40m)
    after_merge_excl = client.get("/api/sessions", params={"exclude_tag": "clase"}).json()
    assert [s["id"] for s in after_merge_excl] == [s_untagged["id"]]
    assert s_clase["id"] not in [s["id"] for s in after_merge_excl]

    # Etiqueta inexistente -> 404
    assert client.put("/api/tags/999999", json={"name": "otra"}).status_code == 404


def test_hu025_static_ui_contracts(client: TestClient) -> None:
    html = client.get("/").text
    assert "bloques encadenados" in html.lower()
    assert "btn-filter-tag-mode" in html
    assert "tags-catalog-container" in html
    assert "hx-floating-tooltip" in html
    assert "ΔE &gt; 0" in html
    assert "cdn.tailwindcss.com" not in html
    assert "cdn.jsdelivr.net" not in html

    css = client.get("/static/css/styles.css").text
    assert "!important" not in css


def test_hu026_sidebar_free_themes_and_clean_header_contracts(client: TestClient) -> None:
    health = client.get("/api/health").json()
    assert health["version"] == "2.0.5"

    html = client.get("/").text
    for required in (
        'id="hx-sidebar"',
        'id="btn-sidebar-open"',
        'id="section-workspace"',
        'id="section-profile"',
        'id="section-shop"',
        'id="section-settings"',
        'id="settings-themes-grid"',
        'id="settings-minimal-mode"',
        'id="sidebar-minimal-mode"',
        'id="today-pulse-rpg"',
        'data-section="workspace"',
        'data-section="profile"',
        'data-section="shop"',
        'data-section="settings"',
    ):
        assert required in html, f"Falta {required} en index.html"

    for removed in (
        'id="btn-header-wallet"',
        'id="btn-header-identity"',
        'id="theme-preview-banner"',
        'data-shop-cat="ui_theme"',
        'data-rpg-nav="true"',
    ):
        assert removed not in html, f"No debe permanecer {removed} en index.html"

    assert "cdn.tailwindcss.com" not in html
    assert "cdn.jsdelivr.net" not in html
    assert "fonts.googleapis.com" not in html

    css = client.get("/static/css/styles.css").text
    assert "!important" not in css
    assert ".hx-sidebar" in css
    assert ".hx-sidebar-link.hidden" in css
    assert ".hx-theme-card" in css


def test_hu016_transversal_saturation_fragmentation_and_focus_unlock_threshold(
    client: TestClient,
) -> None:
    """Valida Saturación/Fragmentación transversales y desbloqueo de HU-016 en 15 sesiones."""
    study_subj = client.post(
        "/api/subjects",
        json={
            "name": "Cálculo HU16",
            "context": "Escuela",
            "tracking_mode": "study",
            "color": "#7aa2f7",
            "weekly_goal_hours": 4,
        },
    )
    assert study_subj.status_code == 201
    study_subj_id = study_subj.json()["id"]

    study_topic = client.post(
        "/api/topics",
        json={"subject_id": study_subj_id, "name": "Integrales HU16"},
    )
    assert study_topic.status_code == 201
    study_topic_id = study_topic.json()["id"]

    work_subj = client.post(
        "/api/subjects",
        json={
            "name": "Core HU16",
            "context": "Trabajo",
            "tracking_mode": "work",
            "color": "#2dd4bf",
            "weekly_goal_hours": 6,
        },
    )
    assert work_subj.status_code == 201
    work_subj_id = work_subj.json()["id"]

    # Crear 3 sesiones iniciales (2 Estudio, 1 Trabajo; una de Estudio con #clase)
    s1 = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj_id,
            "topic_id": study_topic_id,
            "session_date": "2026-12-01",
            "start_time": "09:00",
            "end_time": "09:50",
            "actual_end_time": "09:55",
            "timer_mode": "pomodoro",
            "break_minutes": 5,
            "paused_minutes": 0,
            "pause_events": [{"type": "break", "at_net_min": 25, "duration_sec": 300}],
            "interruptions_count": 0,
            "energy_level": 4,
            "post_energy_level": 5,
            "activities": ["recuperacion_activa"],
            "medium": "paper_and_screen",
            "ai_delegation_level": 0,
            "perceived_effort": "fluida",
        },
    )
    assert s1.status_code == 201

    s2 = client.post(
        "/api/sessions",
        json={
            "subject_id": study_subj_id,
            "topic_id": study_topic_id,
            "session_date": "2026-12-01",
            "start_time": "12:00",
            "end_time": "12:50",
            "actual_end_time": "13:00",
            "timer_mode": "free_stopwatch",
            "break_minutes": 0,
            "paused_minutes": 10,
            "pause_events": [{"type": "pause", "at_net_min": 14, "duration_sec": 600}],
            "interruptions_count": 2,
            "energy_level": 4,
            "post_energy_level": 2,
            "activities": ["pasiva"],
            "medium": "screen_only",
            "ai_delegation_level": 0,
            "perceived_effort": "pesada",
            "tags": ["clase"],
        },
    )
    assert s2.status_code == 201

    s3 = client.post(
        "/api/sessions",
        json={
            "subject_id": work_subj_id,
            "session_date": "2026-12-01",
            "start_time": "15:00",
            "end_time": "15:40",
            "actual_end_time": "15:40",
            "timer_mode": "free_stopwatch",
            "break_minutes": 0,
            "paused_minutes": 0,
            "pause_events": [],
            "interruptions_count": 0,
            "energy_level": 3,
            "post_energy_level": 3,
            "activities": ["programacion"],
            "ai_delegation_level": 1,
            "perceived_effort": "fluida",
        },
    )
    assert s3.status_code == 201

    # Con 3 sesiones cronometradas (< 15): unlocked == False, pero métricas y transversales ya cuadran
    all_summary = client.get("/api/analytics/summary").json()
    study_summary = client.get("/api/analytics/summary", params={"tracking_mode": "study"}).json()
    study_no_class = client.get(
        "/api/analytics/summary",
        params={"tracking_mode": "study", "exclude_tag": "clase"},
    ).json()

    # Saturación transversal combina las 3 sesiones (50+50+40 = 140m = 2.33h)
    assert len(all_summary["work_daily_saturation"]) == 1
    assert all_summary["work_daily_saturation"][0]["total_work_hours"] == 2.33
    assert all_summary["work_daily_saturation"][0]["session_count"] == 3
    # Fragmentación y Saturación ahora también se poblan en modo Estudio
    assert len(study_summary["work_daily_saturation"]) == 1
    assert study_summary["work_daily_saturation"][0]["session_count"] == 2
    assert len(study_summary["work_fragmentation_impact"]) == 2
    # Excluir #clase deja solo s1 (50m = 0.83h, ΔE = +1.0)
    assert study_no_class["work_daily_saturation"][0]["session_count"] == 1
    assert study_no_class["work_daily_saturation"][0]["avg_energy_delta"] == 1.0

    fa_locked = all_summary["focus_analytics"]
    assert fa_locked["global_timed_sessions_count"] == 3
    assert fa_locked["min_sessions_required"] == 15
    assert fa_locked["unlocked"] is False
    assert fa_locked["timeline_sessions_count"] == 3
    assert fa_locked["insight"]["peak_distraction_band"] == "10–20m"
    assert fa_locked["insight"]["peak_break_band"] == "20–30m"
    assert fa_locked["insight"]["clean_sessions_count"] == 2

    patterns_locked = {p["pattern_key"]: p for p in fa_locked["break_pattern_comparison"]}
    assert set(patterns_locked.keys()) == {"chained", "continuous", "with_distractions"}
    assert patterns_locked["chained"]["avg_energy_delta"] == 1.0
    assert patterns_locked["with_distractions"]["avg_energy_delta"] == -2.0
    assert patterns_locked["continuous"]["avg_energy_delta"] == 0.0

    eff_slots = {item["label"]: item for item in fa_locked["efficiency_by_time_slot"]}
    assert "Mañana" in eff_slots
    assert "Tarde" in eff_slots

    # Agregar 12 sesiones cronometradas más para llegar a exactamente 15 globales
    for idx in range(12):
        day = f"2026-12-{2 + idx:02d}"
        res = client.post(
            "/api/sessions",
            json={
                "subject_id": work_subj_id if idx % 2 == 0 else study_subj_id,
                "topic_id": None if idx % 2 == 0 else study_topic_id,
                "session_date": day,
                "start_time": "10:00",
                "end_time": "10:30",
                "actual_end_time": "10:30",
                "timer_mode": "pomodoro",
                "break_minutes": 0,
                "paused_minutes": 0,
                "pause_events": [],
                "interruptions_count": 0,
                "energy_level": 4,
                "post_energy_level": 4,
                "activities": ["programacion"] if idx % 2 == 0 else ["recuperacion_activa"],
                "medium": "paper_and_screen" if idx % 2 != 0 else None,
                "ai_delegation_level": 0,
                "perceived_effort": "fluida",
            },
        )
        assert res.status_code == 201

    unlocked_summary = client.get("/api/analytics/summary").json()
    assert unlocked_summary["focus_analytics"]["global_timed_sessions_count"] == 15
    assert unlocked_summary["focus_analytics"]["unlocked"] is True

    # Filtrar por un subconjunto pequeño mantiene unlocked=True porque el umbral es global
    narrow = client.get(
        "/api/analytics/summary",
        params={"date_from": "2026-12-01", "date_to": "2026-12-01"},
    ).json()
    assert narrow["focus_analytics"]["global_timed_sessions_count"] == 15
    assert narrow["focus_analytics"]["unlocked"] is True
    assert narrow["focus_analytics"]["filtered_timed_sessions_count"] == 3


def test_hu016_static_ui_contracts(client: TestClient) -> None:
    html = client.get("/").text
    for required in (
        'id="dashboard-focus-energy-section"',
        'id="dashboard-focus-hu016-row"',
        'id="chart-concentration-bands"',
        'id="chart-break-patterns"',
        'id="chart-focus-efficiency"',
        'id="break-pattern-view-energy"',
        'id="break-pattern-view-fluency"',
        'id="focus-eff-view-slot"',
        'id="focus-eff-view-subject"',
        'id="subtitle-work-saturation"',
        'id="dashboard-shared-row"',
        "v2.0.5",
    ):
        assert required in html, f"Falta {required} en index.html"
    assert "Impacto de la Fragmentación (Trabajo)" not in html
    assert "cdn.tailwindcss.com" not in html
    assert "cdn.jsdelivr.net" not in html
    assert "fonts.googleapis.com" not in html
