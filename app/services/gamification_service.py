"""Servicio transaccional de Gamificación Ética y Economía RPG (HU-010, v2.0).

Responsabilidades:
- Bootstrap idempotente del catálogo `data/gamification_catalog.json`, perfil único
  (`id=1`), billeteras base (`coins`, `gems`), cosméticos gratuitos por defecto y
  backfill único del historial previo (`v1.2.0` -> `v2.0`).
- Sincronización híbrida tras crear/editar/borrar sesiones:
  * Monedas (`coins`) deterministas por fecha en `currency_ledger` con piso `0`
    (sin deuda ni revocación de compras previas).
  * Logros, títulos exclusivos y gemas (`gems`) de hitos (logros, meta semanal ISO,
    múltiplos de nivel 5) permanentes e idempotentes por `idempotency_key`.
- Operaciones ACID de Perfil, Tienda, Inventario/Equipado y Ledger auditable.

Regla de arquitectura: este servicio no importa FastAPI ni HTTPException.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date
import json
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.domain import (
    DelayedRecallCheck,
    PerceivedEffort,
    StudyMedium,
    TimerMode,
    TrackingMode,
    WorkActivityType,
    WorkBlockType,
)
from app.gamification import (
    ACHIEVEMENT_METRIC_KEYS,
    DEFAULT_WEEKLY_DAYS_GOAL,
    LEVEL_MILESTONE_GEMS,
    WEEKLY_GOAL_GEMS,
    AchievementBranch,
    AchievementMetricsSnapshot,
    AchievementRule,
    BranchProgress,
    ConsistencySnapshot,
    CosmeticCategory,
    CurrencyCode,
    ItemRarity,
    LedgerSourceType,
    UnlockSource,
    build_branch_progress,
    calculate_daily_coin_adjustment,
    calculate_safe_wallet_delta,
    compute_level_milestones_reached,
    evaluate_achievements,
    evaluate_consistency,
)
from app.models import (
    Achievement,
    CosmeticItem,
    CurrencyLedger,
    SessionAppliedTopic,
    StudySession,
    UserAchievement,
    UserInventory,
    UserProfile,
    WalletBalance,
)
from app.schemas import (
    AchievementItemResponse,
    BranchProgressSchema,
    ConsistencyHeatmapDaySchema,
    ConsistencyOverviewSchema,
    EquippedCosmeticSchema,
    ProfileSummaryResponse,
    ProfileUpdateRequest,
    SessionGamificationDeltaSchema,
    ShopCatalogResponse,
    ShopItemResponse,
    UnlockedAchievementBrief,
    WalletBalanceSchema,
    WalletLedgerEntryResponse,
)
from app.services.exceptions import BadRequestError, ConflictError, NotFoundError
from app.time_utils import now_local, today_local

CATALOG_FILE = Path(__file__).resolve().parent.parent.parent / "data" / "gamification_catalog.json"

DEFAULT_THEME_CODE = "tokyo_night"
DEFAULT_EMBLEM_CODE = "emblem_brain"
DEFAULT_TITLE_CODE = "title_aprendiz"
DEFAULT_FREE_CODES = (DEFAULT_THEME_CODE, DEFAULT_EMBLEM_CODE, DEFAULT_TITLE_CODE)

_RETENTION_SUCCESS = frozenset(
    {DelayedRecallCheck.GOOD.value, DelayedRecallCheck.EFFORTFUL_OK.value}
)
_WORK_DESIGN_CODING = frozenset(
    {WorkActivityType.DISENO_PLANEACION.value, WorkActivityType.PROGRAMACION.value}
)
_WORK_TESTING_DEBUG = frozenset(
    {WorkActivityType.PRUEBAS_REVISION.value, WorkActivityType.DEPURACION_BUGFIX.value}
)
_WORK_HARD_EFFORT = frozenset({PerceivedEffort.ME_ATORE.value, PerceivedEffort.PESADA.value})

_PROFILE_ACTIVE_COLUMN_BY_CATEGORY = {
    CosmeticCategory.UI_THEME.value: "active_ui_theme_code",
    CosmeticCategory.EMOJI_BADGE.value: "active_emblem_code",
    CosmeticCategory.TITLE.value: "active_title_code",
}


@dataclass(frozen=True, slots=True)
class _AggregatedUserHistory:
    daily_activity: dict[date, tuple[int, int]]
    global_branch: BranchProgress
    study_branch: BranchProgress
    work_branch: BranchProgress
    consistency: ConsistencySnapshot
    metrics: AchievementMetricsSnapshot


# ---------------------------------------------------------------------------
# Bootstrap idempotente del catálogo y estado base
# ---------------------------------------------------------------------------


def _load_catalog_json(catalog_path: Path = CATALOG_FILE) -> dict[str, Any]:
    return dict(json.loads(catalog_path.read_text(encoding="utf-8")))


def _catalog_and_profile_already_synced(db: Session, raw: dict[str, Any]) -> bool:
    """Comprobación de solo lectura para evitar escrituras innecesarias en arranque."""
    profile = db.get(UserProfile, 1)
    if profile is None or profile.history_synced_at is None:
        return False

    expected_cosmetics = raw.get("cosmetic_items", [])
    expected_achievements = raw.get("achievements", [])

    existing_cosmetics = {
        item.code: item for item in db.scalars(select(CosmeticItem)).all()
    }
    if len(existing_cosmetics) < len(expected_cosmetics):
        return False
    owned_item_ids = set(
        db.scalars(select(UserInventory.item_id).where(UserInventory.is_shiny.is_(False))).all()
    )
    for entry in expected_cosmetics:
        row = existing_cosmetics.get(entry["code"])
        if (
            row is None
            or row.name != entry["name"]
            or row.description != entry["description"]
            or row.price != entry.get("price")
            or row.currency_code != entry.get("currency_code")
            or row.unlock_source != entry.get("unlock_source", UnlockSource.SHOP.value)
            or row.icon_emoji != entry.get("icon_emoji")
            or row.payload_json != entry.get("payload_json", {})
        ):
            return False
        if row.unlock_source == UnlockSource.DEFAULT.value and row.id not in owned_item_ids:
            return False

    existing_achievements = {
        ach.code: ach for ach in db.scalars(select(Achievement)).all()
    }
    if len(existing_achievements) < len(expected_achievements):
        return False
    for entry in expected_achievements:
        ach_row = existing_achievements.get(entry["code"])
        if (
            ach_row is None
            or ach_row.name != entry["name"]
            or ach_row.description != entry["description"]
            or ach_row.target_value != entry["target_value"]
            or ach_row.reward_gems != entry.get("reward_gems", 0)
            or ach_row.reward_title_code != entry.get("reward_title_code")
        ):
            return False

    wallets = {w.currency_code for w in db.scalars(select(WalletBalance)).all()}
    return {CurrencyCode.COINS.value, CurrencyCode.GEMS.value}.issubset(wallets)


def _upsert_catalog_rows(db: Session, raw: dict[str, Any]) -> dict[str, CosmeticItem]:
    existing_cosmetics = {
        item.code: item for item in db.scalars(select(CosmeticItem)).all()
    }
    for entry in raw.get("cosmetic_items", []):
        code = str(entry["code"])
        row = existing_cosmetics.get(code)
        if row is None:
            row = CosmeticItem(
                code=code,
                name=entry["name"],
                description=entry["description"],
                category=entry["category"],
                rarity=entry.get("rarity", ItemRarity.COMUN.value),
                currency_code=entry.get("currency_code"),
                price=entry.get("price"),
                unlock_source=entry.get("unlock_source", UnlockSource.SHOP.value),
                icon_emoji=entry.get("icon_emoji"),
                payload_json=dict(entry.get("payload_json", {})),
                sort_order=int(entry.get("sort_order", 0)),
                is_active=True,
            )
            db.add(row)
            existing_cosmetics[code] = row
        else:
            row.name = entry["name"]
            row.description = entry["description"]
            row.category = entry["category"]
            row.rarity = entry.get("rarity", ItemRarity.COMUN.value)
            row.currency_code = entry.get("currency_code")
            row.price = entry.get("price")
            row.unlock_source = entry.get("unlock_source", UnlockSource.SHOP.value)
            row.icon_emoji = entry.get("icon_emoji")
            row.payload_json = dict(entry.get("payload_json", {}))
            row.sort_order = int(entry.get("sort_order", 0))
            row.is_active = True

    existing_achievements = {
        ach.code: ach for ach in db.scalars(select(Achievement)).all()
    }
    for entry in raw.get("achievements", []):
        code = str(entry["code"])
        ach_row = existing_achievements.get(code)
        if ach_row is None:
            ach_row = Achievement(
                code=code,
                name=entry["name"],
                description=entry["description"],
                branch=entry["branch"],
                icon_emoji=entry["icon_emoji"],
                target_value=int(entry["target_value"]),
                unit_label=entry["unit_label"],
                reward_gems=int(entry.get("reward_gems", 0)),
                reward_coins=int(entry.get("reward_coins", 0)),
                reward_title_code=entry.get("reward_title_code"),
                sort_order=int(entry.get("sort_order", 0)),
                is_active=True,
            )
            db.add(ach_row)
            existing_achievements[code] = ach_row
        else:
            ach_row.name = entry["name"]
            ach_row.description = entry["description"]
            ach_row.branch = entry["branch"]
            ach_row.icon_emoji = entry["icon_emoji"]
            ach_row.target_value = int(entry["target_value"])
            ach_row.unit_label = entry["unit_label"]
            ach_row.reward_gems = int(entry.get("reward_gems", 0))
            ach_row.reward_coins = int(entry.get("reward_coins", 0))
            ach_row.reward_title_code = entry.get("reward_title_code")
            ach_row.sort_order = int(entry.get("sort_order", 0))
            ach_row.is_active = True

    db.flush()
    return existing_cosmetics


def _ensure_wallets_and_profile(
    db: Session,
    cosmetics_by_code: dict[str, CosmeticItem],
) -> UserProfile:
    for currency in (CurrencyCode.COINS.value, CurrencyCode.GEMS.value):
        if db.get(WalletBalance, currency) is None:
            db.add(WalletBalance(currency_code=currency, balance=0, lifetime_earned=0))

    profile = db.get(UserProfile, 1)
    if profile is None:
        profile = UserProfile(
            id=1,
            display_name="Explorador",
            active_title_code=DEFAULT_TITLE_CODE,
            active_ui_theme_code=DEFAULT_THEME_CODE,
            active_emblem_code=DEFAULT_EMBLEM_CODE,
            weekly_days_goal=DEFAULT_WEEKLY_DAYS_GOAL,
            minimal_mode=False,
            pity_counter=0,
        )
        db.add(profile)
    db.flush()

    inventory_rows = list(
        db.scalars(select(UserInventory).options(selectinload(UserInventory.item))).all()
    )
    owned_by_item_id = {row.item_id: row for row in inventory_rows if not row.is_shiny}
    equipped_categories = {
        row.item.category for row in inventory_rows if row.is_equipped and row.item is not None
    }

    default_items: list[CosmeticItem] = []
    seen_codes: set[str] = set()
    for default_code in DEFAULT_FREE_CODES:
        item = cosmetics_by_code.get(default_code)
        if item is not None:
            default_items.append(item)
            seen_codes.add(item.code)
    for item in cosmetics_by_code.values():
        if item.unlock_source == UnlockSource.DEFAULT.value and item.code not in seen_codes:
            default_items.append(item)
            seen_codes.add(item.code)

    for item in default_items:
        inv = owned_by_item_id.get(item.id)
        should_equip = item.category not in equipped_categories
        if inv is None:
            inv = UserInventory(
                item_id=item.id,
                is_shiny=False,
                is_equipped=should_equip,
                quantity=1,
                acquired_via=UnlockSource.DEFAULT.value,
            )
            db.add(inv)
            owned_by_item_id[item.id] = inv
        elif should_equip:
            inv.is_equipped = True

        if should_equip:
            equipped_categories.add(item.category)
            col_name = _PROFILE_ACTIVE_COLUMN_BY_CATEGORY.get(item.category)
            if col_name is not None:
                setattr(profile, col_name, item.code)

    db.flush()
    return profile


def ensure_gamification_bootstrap(
    db: Session,
    *,
    catalog_path: Path = CATALOG_FILE,
    commit: bool = True,
    sync_history: bool = True,
) -> UserProfile:
    """Asegura catálogo JSON, perfil, billeteras, ítems base y backfill único de historial."""
    raw = _load_catalog_json(catalog_path)
    if _catalog_and_profile_already_synced(db, raw):
        profile = db.get(UserProfile, 1)
        assert profile is not None
        return profile

    cosmetics_by_code = _upsert_catalog_rows(db, raw)
    profile = _ensure_wallets_and_profile(db, cosmetics_by_code)

    if sync_history and profile.history_synced_at is None:
        sync_all_gamification(db, commit=False, _already_bootstrapped=True)
        profile.history_synced_at = now_local()
        db.flush()

    if commit:
        db.commit()
    return profile


def _ensure_initialized(db: Session) -> UserProfile:
    """Garantiza que el perfil, billeteras y catálogo existan dentro de la sesión activa."""
    profile = db.get(UserProfile, 1)
    if profile is not None and db.get(WalletBalance, CurrencyCode.COINS.value) is not None:
        has_catalog = db.scalar(select(CosmeticItem.id).limit(1)) is not None
        if has_catalog:
            return profile
    return ensure_gamification_bootstrap(db, commit=False, sync_history=False)


# ---------------------------------------------------------------------------
# Agregación de historial real (Estudio + Trabajo)
# ---------------------------------------------------------------------------


def _aggregate_user_history(db: Session, weekly_days_goal: int) -> _AggregatedUserHistory:
    sessions = list(
        db.scalars(
            select(StudySession)
            .options(
                selectinload(StudySession.subject),
                selectinload(StudySession.applied_topics).selectinload(SessionAppliedTopic.topic),
            )
            .order_by(
                StudySession.session_date.asc(),
                StudySession.start_time.asc(),
                StudySession.id.asc(),
            )
        ).all()
    )

    daily_minutes: dict[date, int] = defaultdict(int)
    daily_counts: dict[date, int] = defaultdict(int)

    global_xp = 0
    global_min = 0
    study_xp = 0
    study_min = 0
    study_count = 0
    work_xp = 0
    work_min = 0
    work_count = 0

    study_pomodoro_flow = 0
    cross_subject_transfers = 0
    paper_successful_recall = 0
    optimal_window_sessions = 0
    topic_had_stuck: set[int] = set()
    productive_failure_topics: set[int] = set()

    work_deep_uninterrupted = 0
    work_design_coding_min = 0
    work_testing_debug = 0
    work_post_energy_logged = 0
    work_stuck_ready_notes = 0

    for sess in sessions:
        daily_minutes[sess.session_date] += sess.duration_minutes
        daily_counts[sess.session_date] += 1

        global_xp += sess.avatar_xp_earned
        global_min += sess.duration_minutes

        mode = (
            sess.subject.tracking_mode
            if sess.subject is not None
            else TrackingMode.STUDY.value
        )

        # Transferencia aplicada entre espacios distintos (aplica desde Estudio o Trabajo)
        for link in sess.applied_topics:
            if link.topic is not None and link.topic.subject_id != sess.subject_id:
                cross_subject_transfers += 1

        if mode == TrackingMode.WORK.value:
            work_xp += sess.avatar_xp_earned
            work_min += sess.duration_minutes
            work_count += 1

            if (
                sess.work_block_type == WorkBlockType.PROFUNDO.value
                and sess.interruptions_count == 0
                and sess.duration_minutes >= 40
            ):
                work_deep_uninterrupted += 1

            acts = set(sess.activities or [])
            if acts & _WORK_DESIGN_CODING:
                work_design_coding_min += sess.duration_minutes
            if acts & _WORK_TESTING_DEBUG:
                work_testing_debug += 1
            if sess.post_energy_level is not None:
                work_post_energy_logged += 1
            if (
                sess.perceived_effort in _WORK_HARD_EFFORT
                and sess.notes is not None
                and sess.notes.strip() != ""
            ):
                work_stuck_ready_notes += 1
        else:
            study_xp += sess.avatar_xp_earned
            study_min += sess.duration_minutes
            study_count += 1

            if sess.timer_mode == TimerMode.POMODORO_TO_FLOW.value:
                study_pomodoro_flow += 1
            if (
                sess.medium == StudyMedium.PAPER_AND_SCREEN.value
                and sess.delayed_recall_check in _RETENTION_SUCCESS
            ):
                paper_successful_recall += 1
            if sess.was_in_optimal_window:
                optimal_window_sessions += 1
            if sess.topic_id is not None:
                if (
                    sess.topic_id in topic_had_stuck
                    and sess.delayed_recall_check == DelayedRecallCheck.GOOD.value
                ):
                    productive_failure_topics.add(sess.topic_id)
                if sess.perceived_effort == PerceivedEffort.ME_ATORE.value:
                    topic_had_stuck.add(sess.topic_id)

    daily_activity = {
        day: (daily_minutes[day], daily_counts[day]) for day in daily_minutes
    }
    consistency = evaluate_consistency(
        daily_activity=daily_activity,
        weekly_days_goal=weekly_days_goal,
        reference_date=today_local(),
    )

    metrics = AchievementMetricsSnapshot(
        study_pomodoro_to_flow_sessions=study_pomodoro_flow,
        cross_subject_transfers=cross_subject_transfers,
        paper_successful_recall_sessions=paper_successful_recall,
        optimal_window_sessions=optimal_window_sessions,
        productive_failure_topics=len(productive_failure_topics),
        work_deep_uninterrupted_blocks=work_deep_uninterrupted,
        work_design_or_coding_minutes=work_design_coding_min,
        work_testing_or_debug_sessions=work_testing_debug,
        work_post_energy_logged_sessions=work_post_energy_logged,
        work_stuck_ready_to_resume_sessions=work_stuck_ready_notes,
        total_study_minutes=study_min,
        total_work_minutes=work_min,
        qualifying_iso_weeks_count=len(consistency.qualifying_iso_weeks),
    )

    return _AggregatedUserHistory(
        daily_activity=daily_activity,
        global_branch=build_branch_progress("global", global_xp, global_min, len(sessions)),
        study_branch=build_branch_progress("study", study_xp, study_min, study_count),
        work_branch=build_branch_progress("work", work_xp, work_min, work_count),
        consistency=consistency,
        metrics=metrics,
    )


# ---------------------------------------------------------------------------
# Movimientos de billetera y sincronización híbrida con sesiones
# ---------------------------------------------------------------------------


def _apply_wallet_ledger_entry(
    db: Session,
    *,
    currency_code: str,
    requested_delta: int,
    source_type: LedgerSourceType,
    reference_key: str,
    idempotency_key: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> int:
    """Registra un asiento inmutable en `currency_ledger` respetando idempotencia y piso 0.

    Devuelve el delta efectivo aplicado (`0` si ya existía `idempotency_key` o si el
    saldo ya estaba en 0 ante un ajuste negativo).
    """
    if requested_delta == 0:
        return 0

    if idempotency_key is not None:
        exists = db.scalar(
            select(CurrencyLedger.id).where(CurrencyLedger.idempotency_key == idempotency_key)
        )
        if exists is not None:
            return 0

    wallet = db.get(WalletBalance, currency_code)
    if wallet is None:
        wallet = WalletBalance(currency_code=currency_code, balance=0, lifetime_earned=0)
        db.add(wallet)
        db.flush()

    effective_delta, new_balance = calculate_safe_wallet_delta(wallet.balance, requested_delta)
    if effective_delta == 0:
        return 0

    wallet.balance = new_balance
    if source_type != LedgerSourceType.SHOP_PURCHASE:
        wallet.lifetime_earned = max(0, wallet.lifetime_earned + effective_delta)

    db.add(
        CurrencyLedger(
            currency_code=currency_code,
            delta=effective_delta,
            balance_after=new_balance,
            source_type=source_type.value,
            reference_key=reference_key,
            idempotency_key=idempotency_key,
            metadata_json=dict(metadata or {}),
        )
    )
    db.flush()
    return effective_delta


def _grant_item_to_inventory(
    db: Session,
    item: CosmeticItem,
    *,
    acquired_via: UnlockSource,
) -> UserInventory:
    existing = db.scalar(
        select(UserInventory).where(
            UserInventory.item_id == item.id,
            UserInventory.is_shiny.is_(False),
        )
    )
    if existing is not None:
        return existing

    inv = UserInventory(
        item_id=item.id,
        is_shiny=False,
        is_equipped=False,
        quantity=1,
        acquired_via=acquired_via.value,
    )
    db.add(inv)
    db.flush()
    return inv


def sync_gamification_for_dates(
    db: Session,
    affected_dates: set[date],
    *,
    commit: bool = False,
    _already_bootstrapped: bool = False,
) -> SessionGamificationDeltaSchema:
    """Sincroniza monedas diarias (piso 0) e hitos permanentes (logros/gemas)."""
    profile = (
        db.get(UserProfile, 1) if _already_bootstrapped else _ensure_initialized(db)
    )
    assert profile is not None

    coins_delta_total = 0
    gems_delta_total = 0

    # 1. Ajuste determinista de monedas por fecha afectada
    for day in sorted(affected_dates):
        day_iso = day.isoformat()
        total_day_minutes = int(
            db.scalar(
                select(func.coalesce(func.sum(StudySession.duration_minutes), 0)).where(
                    StudySession.session_date == day
                )
            )
            or 0
        )
        already_recorded = int(
            db.scalar(
                select(func.coalesce(func.sum(CurrencyLedger.delta), 0)).where(
                    CurrencyLedger.currency_code == CurrencyCode.COINS.value,
                    CurrencyLedger.source_type == LedgerSourceType.SESSION_DAILY.value,
                    CurrencyLedger.reference_key == day_iso,
                )
            )
            or 0
        )
        requested_delta = calculate_daily_coin_adjustment(total_day_minutes, already_recorded)
        if requested_delta != 0:
            applied = _apply_wallet_ledger_entry(
                db,
                currency_code=CurrencyCode.COINS.value,
                requested_delta=requested_delta,
                source_type=LedgerSourceType.SESSION_DAILY,
                reference_key=day_iso,
                metadata={"total_daily_minutes": total_day_minutes},
            )
            coins_delta_total += applied

    # 2. Evaluación de hitos permanentes e idempotentes (semanas meta, nivel 5N, logros)
    history = _aggregate_user_history(db, profile.weekly_days_goal)

    for week_label in history.consistency.qualifying_iso_weeks:
        gems_delta_total += _apply_wallet_ledger_entry(
            db,
            currency_code=CurrencyCode.GEMS.value,
            requested_delta=WEEKLY_GOAL_GEMS,
            source_type=LedgerSourceType.WEEKLY_GOAL,
            reference_key=week_label,
            idempotency_key=f"weekly_goal:{week_label}",
            metadata={"weekly_days_goal": profile.weekly_days_goal},
        )

    for milestone_level in compute_level_milestones_reached(history.global_branch.level):
        gems_delta_total += _apply_wallet_ledger_entry(
            db,
            currency_code=CurrencyCode.GEMS.value,
            requested_delta=LEVEL_MILESTONE_GEMS,
            source_type=LedgerSourceType.LEVEL_MILESTONE,
            reference_key=f"lvl_{milestone_level}",
            idempotency_key=f"level_milestone:{milestone_level}",
            metadata={"level": milestone_level},
        )

    achievements = list(
        db.scalars(
            select(Achievement)
            .options(selectinload(Achievement.user_unlock))
            .where(Achievement.is_active.is_(True))
            .order_by(Achievement.sort_order.asc(), Achievement.id.asc())
        ).all()
    )
    cosmetics_by_code = {
        item.code: item for item in db.scalars(select(CosmeticItem)).all()
    }
    rules = [
        AchievementRule(
            code=ach.code,
            metric_key=ACHIEVEMENT_METRIC_KEYS[ach.code],
            target_value=ach.target_value,
        )
        for ach in achievements
        if ach.code in ACHIEVEMENT_METRIC_KEYS
    ]
    evals_by_code = {
        item.code: item for item in evaluate_achievements(history.metrics, rules)
    }

    newly_unlocked: list[UnlockedAchievementBrief] = []
    for ach in achievements:
        if ach.user_unlock is not None:
            continue
        evaluation = evals_by_code.get(ach.code)
        if evaluation is None or not evaluation.unlocked:
            continue

        db.add(
            UserAchievement(
                achievement_id=ach.id,
                evidence_snapshot={
                    "current_value": evaluation.current_value,
                    "target_value": evaluation.target_value,
                    "unit_label": ach.unit_label,
                },
            )
        )
        db.flush()

        if ach.reward_gems > 0:
            gems_delta_total += _apply_wallet_ledger_entry(
                db,
                currency_code=CurrencyCode.GEMS.value,
                requested_delta=ach.reward_gems,
                source_type=LedgerSourceType.ACHIEVEMENT,
                reference_key=ach.code,
                idempotency_key=f"achievement:{ach.code}:gems",
                metadata={"achievement_name": ach.name},
            )
        if ach.reward_coins > 0:
            coins_delta_total += _apply_wallet_ledger_entry(
                db,
                currency_code=CurrencyCode.COINS.value,
                requested_delta=ach.reward_coins,
                source_type=LedgerSourceType.ACHIEVEMENT,
                reference_key=ach.code,
                idempotency_key=f"achievement:{ach.code}:coins",
                metadata={"achievement_name": ach.name},
            )

        reward_title_name: str | None = None
        if ach.reward_title_code:
            title_item = cosmetics_by_code.get(ach.reward_title_code)
            if title_item is not None:
                _grant_item_to_inventory(db, title_item, acquired_via=UnlockSource.ACHIEVEMENT)
                reward_title_name = title_item.name

        newly_unlocked.append(
            UnlockedAchievementBrief(
                code=ach.code,
                name=ach.name,
                icon_emoji=ach.icon_emoji,
                reward_gems=ach.reward_gems,
                reward_title_name=reward_title_name,
            )
        )

    if commit:
        db.commit()

    return SessionGamificationDeltaSchema(
        coins_delta=coins_delta_total,
        gems_delta=gems_delta_total,
        newly_unlocked_achievements=newly_unlocked,
    )


def sync_all_gamification(
    db: Session,
    *,
    commit: bool = False,
    _already_bootstrapped: bool = False,
) -> SessionGamificationDeltaSchema:
    """Recorre todas las fechas con sesiones para acreditar historial previo sin duplicar."""
    all_dates = set(db.scalars(select(StudySession.session_date).distinct()).all())
    return sync_gamification_for_dates(
        db,
        affected_dates=all_dates,
        commit=commit,
        _already_bootstrapped=_already_bootstrapped,
    )


# ---------------------------------------------------------------------------
# Lectura y mutación de Perfil, Logros, Tienda, Inventario y Ledger
# ---------------------------------------------------------------------------


def get_weekly_days_goal(db: Session) -> int:
    """Devuelve la meta semanal flexible configurada en perfil (fallback 4)."""
    goal = db.scalar(select(UserProfile.weekly_days_goal).where(UserProfile.id == 1))
    return int(goal) if goal is not None else DEFAULT_WEEKLY_DAYS_GOAL


def _branch_to_schema(branch: BranchProgress) -> BranchProgressSchema:
    return BranchProgressSchema(
        mode=branch.mode,
        total_xp=branch.total_xp,
        total_minutes=branch.total_minutes,
        session_count=branch.session_count,
        level=branch.level,
        current_level_xp=branch.current_level_xp,
        xp_for_next_level=branch.xp_for_next_level,
        xp_into_level=branch.xp_into_level,
        progress_pct=branch.progress_pct,
    )


def _cosmetic_to_equipped_schema(item: CosmeticItem | None) -> EquippedCosmeticSchema | None:
    if item is None:
        return None
    return EquippedCosmeticSchema(
        code=item.code,
        name=item.name,
        category=CosmeticCategory(item.category),
        icon_emoji=item.icon_emoji,
        payload_json=dict(item.payload_json or {}),
    )


def get_profile_summary(db: Session) -> ProfileSummaryResponse:
    """Devuelve la ficha RPG completa, billeteras, ramas Estudio/Trabajo y ritmo."""
    profile = _ensure_initialized(db)
    history = _aggregate_user_history(db, profile.weekly_days_goal)

    wallets_rows = list(db.scalars(select(WalletBalance)).all())
    wallets = {
        row.currency_code: WalletBalanceSchema(
            currency_code=row.currency_code,
            balance=row.balance,
            lifetime_earned=row.lifetime_earned,
        )
        for row in wallets_rows
    }
    coins_balance = wallets.get(CurrencyCode.COINS.value, WalletBalanceSchema(currency_code="coins", balance=0, lifetime_earned=0)).balance
    gems_balance = wallets.get(CurrencyCode.GEMS.value, WalletBalanceSchema(currency_code="gems", balance=0, lifetime_earned=0)).balance

    active_codes = [
        c
        for c in (
            profile.active_ui_theme_code,
            profile.active_emblem_code,
            profile.active_title_code,
        )
        if c
    ]
    cosmetics_by_code = (
        {
            item.code: item
            for item in db.scalars(
                select(CosmeticItem).where(CosmeticItem.code.in_(active_codes))
            ).all()
        }
        if active_codes
        else {}
    )

    achievements_total = int(
        db.scalar(select(func.count(Achievement.id)).where(Achievement.is_active.is_(True))) or 0
    )
    achievements_unlocked = int(
        db.scalar(select(func.count(UserAchievement.achievement_id))) or 0
    )

    consistency_schema = ConsistencyOverviewSchema(
        weekly_days_goal=history.consistency.weekly_days_goal,
        active_days_this_week=history.consistency.active_days_this_week,
        goal_met_this_week=history.consistency.goal_met_this_week,
        rolling_14d_active_days=history.consistency.rolling_14d_active_days,
        rolling_14d_total_days=history.consistency.rolling_14d_total_days,
        qualifying_iso_weeks_count=len(history.consistency.qualifying_iso_weeks),
        heatmap_28d=[
            ConsistencyHeatmapDaySchema(
                day=cell.day,
                minutes=cell.minutes,
                sessions_count=cell.sessions_count,
                intensity=cell.intensity,
            )
            for cell in history.consistency.heatmap_28d
        ],
    )

    return ProfileSummaryResponse(
        display_name=profile.display_name,
        weekly_days_goal=profile.weekly_days_goal,
        minimal_mode=profile.minimal_mode,
        active_ui_theme_code=profile.active_ui_theme_code,
        active_emblem_code=profile.active_emblem_code,
        active_title_code=profile.active_title_code,
        equipped_theme=_cosmetic_to_equipped_schema(
            cosmetics_by_code.get(profile.active_ui_theme_code)
        ),
        equipped_emblem=_cosmetic_to_equipped_schema(
            cosmetics_by_code.get(profile.active_emblem_code)
        ),
        equipped_title=(
            _cosmetic_to_equipped_schema(cosmetics_by_code.get(profile.active_title_code))
            if profile.active_title_code
            else None
        ),
        wallets=wallets,
        coins_balance=coins_balance,
        gems_balance=gems_balance,
        global_progress=_branch_to_schema(history.global_branch),
        study_progress=_branch_to_schema(history.study_branch),
        work_progress=_branch_to_schema(history.work_branch),
        consistency=consistency_schema,
        achievements_unlocked=achievements_unlocked,
        achievements_total=achievements_total,
    )


def update_profile(db: Session, payload: ProfileUpdateRequest) -> ProfileSummaryResponse:
    """Actualiza preferencias del perfil y evalúa metas semanales si cambió la meta."""
    profile = _ensure_initialized(db)
    fields_set = payload.model_fields_set

    if "display_name" in fields_set and payload.display_name is not None:
        profile.display_name = payload.display_name
    goal_changed = False
    if "weekly_days_goal" in fields_set and payload.weekly_days_goal is not None:
        if profile.weekly_days_goal != payload.weekly_days_goal:
            profile.weekly_days_goal = payload.weekly_days_goal
            goal_changed = True
    if "minimal_mode" in fields_set and payload.minimal_mode is not None:
        profile.minimal_mode = payload.minimal_mode

    db.flush()
    if goal_changed:
        sync_gamification_for_dates(db, affected_dates=set(), commit=False)
    db.commit()
    return get_profile_summary(db)


def list_achievements(db: Session) -> list[AchievementItemResponse]:
    """Lista los 12 logros duales con progreso actual y estado de desbloqueo."""
    profile = _ensure_initialized(db)
    history = _aggregate_user_history(db, profile.weekly_days_goal)

    achievements = list(
        db.scalars(
            select(Achievement)
            .options(selectinload(Achievement.user_unlock))
            .where(Achievement.is_active.is_(True))
            .order_by(Achievement.sort_order.asc(), Achievement.id.asc())
        ).all()
    )
    title_codes = [a.reward_title_code for a in achievements if a.reward_title_code]
    titles_by_code = (
        {
            item.code: item.name
            for item in db.scalars(
                select(CosmeticItem).where(CosmeticItem.code.in_(title_codes))
            ).all()
        }
        if title_codes
        else {}
    )

    rules = [
        AchievementRule(
            code=ach.code,
            metric_key=ACHIEVEMENT_METRIC_KEYS[ach.code],
            target_value=ach.target_value,
        )
        for ach in achievements
        if ach.code in ACHIEVEMENT_METRIC_KEYS
    ]
    evals_by_code = {
        item.code: item for item in evaluate_achievements(history.metrics, rules)
    }

    responses: list[AchievementItemResponse] = []
    for ach in achievements:
        ev = evals_by_code.get(ach.code)
        is_unlocked = ach.user_unlock is not None
        current_value = ev.current_value if ev is not None else 0
        progress_pct = 100.0 if is_unlocked else (ev.progress_pct if ev is not None else 0.0)
        responses.append(
            AchievementItemResponse(
                code=ach.code,
                name=ach.name,
                description=ach.description,
                branch=AchievementBranch(ach.branch),
                icon_emoji=ach.icon_emoji,
                current_value=max(current_value, ach.target_value) if is_unlocked else current_value,
                target_value=ach.target_value,
                unit_label=ach.unit_label,
                progress_pct=progress_pct,
                unlocked=is_unlocked,
                unlocked_at=ach.user_unlock.unlocked_at if ach.user_unlock is not None else None,
                reward_gems=ach.reward_gems,
                reward_coins=ach.reward_coins,
                reward_title_code=ach.reward_title_code,
                reward_title_name=(
                    titles_by_code.get(ach.reward_title_code) if ach.reward_title_code else None
                ),
            )
        )
    return responses


def list_shop_and_inventory(db: Session) -> ShopCatalogResponse:
    """Devuelve el catálogo unificado de Tienda e Inventario con estado de compra/equipado."""
    _ensure_initialized(db)
    wallets = {
        row.currency_code: row.balance for row in db.scalars(select(WalletBalance)).all()
    }
    coins_balance = wallets.get(CurrencyCode.COINS.value, 0)
    gems_balance = wallets.get(CurrencyCode.GEMS.value, 0)

    items = list(
        db.scalars(
            select(CosmeticItem)
            .options(selectinload(CosmeticItem.inventory_entries))
            .where(CosmeticItem.is_active.is_(True))
            .order_by(CosmeticItem.sort_order.asc(), CosmeticItem.id.asc())
        ).all()
    )

    result_items: list[ShopItemResponse] = []
    for item in items:
        owned_entries = list(item.inventory_entries)
        owned = len(owned_entries) > 0
        equipped = any(entry.is_equipped for entry in owned_entries)
        is_shiny = any(entry.is_shiny for entry in owned_entries)
        can_afford = (
            not owned
            and item.unlock_source == UnlockSource.SHOP.value
            and item.currency_code is not None
            and item.price is not None
            and wallets.get(item.currency_code, 0) >= item.price
        )
        result_items.append(
            ShopItemResponse(
                code=item.code,
                name=item.name,
                description=item.description,
                category=CosmeticCategory(item.category),
                rarity=ItemRarity(item.rarity),
                currency_code=(
                    CurrencyCode(item.currency_code) if item.currency_code is not None else None
                ),
                price=item.price,
                unlock_source=UnlockSource(item.unlock_source),
                icon_emoji=item.icon_emoji,
                payload_json=dict(item.payload_json or {}),
                owned=owned,
                equipped=equipped,
                is_shiny=is_shiny,
                can_afford=can_afford,
            )
        )

    return ShopCatalogResponse(
        coins_balance=coins_balance,
        gems_balance=gems_balance,
        items=result_items,
    )


def buy_cosmetic_item(db: Session, item_code: str) -> ShopCatalogResponse:
    """Compra un cosmético de tienda en una sola transacción ACID."""
    _ensure_initialized(db)
    item = db.scalar(
        select(CosmeticItem)
        .options(selectinload(CosmeticItem.inventory_entries))
        .where(CosmeticItem.code == item_code, CosmeticItem.is_active.is_(True))
    )
    if item is None:
        raise NotFoundError(f"No existe el cosmético '{item_code}'.")

    if item.unlock_source != UnlockSource.SHOP.value or item.currency_code is None or item.price is None:
        raise BadRequestError(
            f"El cosmético '{item.name}' no está disponible para compra directa en tienda."
        )

    if any(not entry.is_shiny for entry in item.inventory_entries):
        raise ConflictError(f"Ya posees '{item.name}' en tu inventario.")

    wallet = db.get(WalletBalance, item.currency_code)
    current_balance = wallet.balance if wallet is not None else 0
    if current_balance < item.price:
        currency_label = "monedas" if item.currency_code == CurrencyCode.COINS.value else "gemas"
        raise BadRequestError(
            f"Saldo insuficiente: necesitas {item.price} {currency_label} y tienes {current_balance}."
        )

    _apply_wallet_ledger_entry(
        db,
        currency_code=item.currency_code,
        requested_delta=-item.price,
        source_type=LedgerSourceType.SHOP_PURCHASE,
        reference_key=item.code,
        metadata={"item_name": item.name, "category": item.category},
    )
    _grant_item_to_inventory(db, item, acquired_via=UnlockSource.SHOP)
    db.commit()
    return list_shop_and_inventory(db)


def equip_cosmetic_item(db: Session, item_code: str) -> ProfileSummaryResponse:
    """Equipa un cosmético poseído, desequipando cualquier otro de la misma categoría."""
    profile = _ensure_initialized(db)
    item = db.scalar(
        select(CosmeticItem).where(CosmeticItem.code == item_code, CosmeticItem.is_active.is_(True))
    )
    if item is None:
        raise NotFoundError(f"No existe el cosmético '{item_code}'.")

    target_entry = db.scalar(
        select(UserInventory).where(UserInventory.item_id == item.id).limit(1)
    )
    if target_entry is None and (
        item.category == CosmeticCategory.UI_THEME.value
        or item.unlock_source == UnlockSource.DEFAULT.value
    ):
        target_entry = _grant_item_to_inventory(db, item, acquired_via=UnlockSource.DEFAULT)
    if target_entry is None:
        raise BadRequestError(
            f"Aún no has desbloqueado '{item.name}'. Desbloquéalo antes de equiparlo."
        )

    same_category_entries = list(
        db.scalars(
            select(UserInventory)
            .join(CosmeticItem, UserInventory.item_id == CosmeticItem.id)
            .where(CosmeticItem.category == item.category)
        ).all()
    )
    for entry in same_category_entries:
        entry.is_equipped = entry.id == target_entry.id

    col_name = _PROFILE_ACTIVE_COLUMN_BY_CATEGORY.get(item.category)
    if col_name is not None:
        setattr(profile, col_name, item.code)

    db.commit()
    return get_profile_summary(db)


def list_wallet_ledger(db: Session, *, limit: int = 30) -> list[WalletLedgerEntryResponse]:
    """Devuelve los movimientos recientes del ledger de monedas y gemas."""
    _ensure_initialized(db)
    safe_limit = max(1, min(100, limit))
    rows = list(
        db.scalars(
            select(CurrencyLedger)
            .order_by(CurrencyLedger.id.desc())
            .limit(safe_limit)
        ).all()
    )
    return [
        WalletLedgerEntryResponse(
            id=row.id,
            currency_code=row.currency_code,
            delta=row.delta,
            balance_after=row.balance_after,
            source_type=LedgerSourceType(row.source_type),
            reference_key=row.reference_key,
            metadata_json=dict(row.metadata_json or {}),
            created_at=row.created_at,
        )
        for row in rows
    ]
