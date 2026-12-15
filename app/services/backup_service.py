"""Servicio de exportación de respaldo JSON completo de Heurix (HU-020)."""

from __future__ import annotations

from datetime import date, datetime, time
import json
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.config import APP_NAME, APP_VERSION, get_settings
from app.models import (
    CurrencyLedger,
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
from app.services.gamification_service import ensure_gamification_bootstrap
from app.time_utils import now_local


def _iso_date(val: date | None) -> str | None:
    return val.isoformat() if val is not None else None


def _iso_datetime(val: datetime | None) -> str | None:
    return val.isoformat() if val is not None else None


def _iso_time(val: time | None) -> str | None:
    return val.strftime("%H:%M:%S") if val is not None else None


def build_full_backup_payload(db: Session) -> dict[str, Any]:
    """Construye un snapshot JSON estructurado y completo del estado local de Heurix."""
    ensure_gamification_bootstrap(db, commit=False)
    exported_now = now_local()

    subjects = list(db.scalars(select(Subject).order_by(Subject.id.asc())).all())
    topics = list(db.scalars(select(Topic).order_by(Topic.id.asc())).all())
    tags = list(db.scalars(select(Tag).order_by(Tag.id.asc())).all())
    sessions = list(
        db.scalars(
            select(StudySession)
            .options(
                selectinload(StudySession.applied_topics),
                selectinload(StudySession.session_tags).selectinload(SessionTag.tag),
            )
            .order_by(
                StudySession.session_date.asc(),
                StudySession.start_time.asc(),
                StudySession.id.asc(),
            )
        ).all()
    )
    profile = db.get(UserProfile, 1)
    balances = list(
        db.scalars(select(WalletBalance).order_by(WalletBalance.currency_code.asc())).all()
    )
    ledger = list(db.scalars(select(CurrencyLedger).order_by(CurrencyLedger.id.asc())).all())
    inventory = list(
        db.scalars(
            select(UserInventory)
            .options(selectinload(UserInventory.item))
            .order_by(UserInventory.id.asc())
        ).all()
    )
    user_achievements = list(
        db.scalars(
            select(UserAchievement)
            .options(selectinload(UserAchievement.achievement))
            .order_by(UserAchievement.unlocked_at.asc(), UserAchievement.achievement_id.asc())
        ).all()
    )

    subjects_data = [
        {
            "id": s.id,
            "name": s.name,
            "context": s.context,
            "tracking_mode": s.tracking_mode,
            "color": s.color,
            "weekly_goal_hours": s.weekly_goal_hours,
            "created_at": _iso_datetime(s.created_at),
        }
        for s in subjects
    ]

    topics_data = [
        {
            "id": t.id,
            "subject_id": t.subject_id,
            "name": t.name,
            "parent_topic_id": t.parent_topic_id,
            "merged_aliases": list(t.merged_aliases or []),
            "target_exam_date": _iso_date(t.target_exam_date),
            "last_reviewed_at": _iso_datetime(t.last_reviewed_at),
            "estimated_stability_days": t.estimated_stability_days,
            "empirical_difficulty": t.empirical_difficulty,
            "review_count": t.review_count,
            "mastery_xp": t.mastery_xp,
            "mastery_tier": t.mastery_tier,
            "created_at": _iso_datetime(t.created_at),
        }
        for t in topics
    ]

    tags_data = [
        {
            "id": tag.id,
            "name": tag.name,
            "slug": tag.slug,
            "color": tag.color,
            "created_at": _iso_datetime(tag.created_at),
        }
        for tag in tags
    ]

    sessions_data = [
        {
            "id": sess.id,
            "subject_id": sess.subject_id,
            "topic_id": sess.topic_id,
            "session_date": _iso_date(sess.session_date),
            "start_time": _iso_time(sess.start_time),
            "end_time": _iso_time(sess.end_time),
            "actual_end_time": _iso_time(sess.actual_end_time),
            "duration_minutes": sess.duration_minutes,
            "time_slot": sess.time_slot,
            "timer_mode": sess.timer_mode,
            "breaks_taken": sess.breaks_taken,
            "break_minutes": sess.break_minutes,
            "paused_minutes": sess.paused_minutes,
            "pause_events": list(sess.pause_events) if sess.pause_events is not None else None,
            "interruptions_count": sess.interruptions_count,
            "energy_level": sess.energy_level,
            "post_energy_level": sess.post_energy_level,
            "work_block_type": sess.work_block_type,
            "delayed_recall_check": sess.delayed_recall_check,
            "days_since_last_touch": sess.days_since_last_touch,
            "was_in_optimal_window": sess.was_in_optimal_window,
            "activities": list(sess.activities or []),
            "medium": sess.medium,
            "ai_delegation_level": sess.ai_delegation_level,
            "ai_design_mode": sess.ai_design_mode,
            "processing_modality": sess.processing_modality,
            "perceived_effort": sess.perceived_effort,
            "daily_sequence_type": sess.daily_sequence_type,
            "same_topic_daily_block_index": sess.same_topic_daily_block_index,
            "progress_layer": sess.progress_layer,
            "avatar_xp_earned": sess.avatar_xp_earned,
            "mastery_xp_earned": sess.mastery_xp_earned,
            "notes": sess.notes,
            "experimental_modules": dict(sess.experimental_modules or {}),
            "applied_topic_ids": sorted(link.topic_id for link in sess.applied_topics),
            "tags": sorted(link.tag.slug for link in sess.session_tags if link.tag is not None),
            "created_at": _iso_datetime(sess.created_at),
        }
        for sess in sessions
    ]

    profile_data: dict[str, Any] | None = None
    if profile is not None:
        profile_data = {
            "id": profile.id,
            "display_name": profile.display_name,
            "active_title_code": profile.active_title_code,
            "active_ui_theme_code": profile.active_ui_theme_code,
            "active_emblem_code": profile.active_emblem_code,
            "weekly_days_goal": profile.weekly_days_goal,
            "minimal_mode": profile.minimal_mode,
            "pity_counter": profile.pity_counter,
            "history_synced_at": _iso_datetime(profile.history_synced_at),
            "updated_at": _iso_datetime(profile.updated_at),
        }

    wallet_data = {
        "balances": [
            {
                "currency_code": b.currency_code,
                "balance": b.balance,
                "lifetime_earned": b.lifetime_earned,
                "updated_at": _iso_datetime(b.updated_at),
            }
            for b in balances
        ],
        "ledger": [
            {
                "id": entry.id,
                "currency_code": entry.currency_code,
                "delta": entry.delta,
                "balance_after": entry.balance_after,
                "source_type": entry.source_type,
                "reference_key": entry.reference_key,
                "idempotency_key": entry.idempotency_key,
                "metadata_json": dict(entry.metadata_json or {}),
                "created_at": _iso_datetime(entry.created_at),
            }
            for entry in ledger
        ],
    }

    inventory_data = [
        {
            "id": inv.id,
            "item_id": inv.item_id,
            "item_code": inv.item.code if inv.item is not None else None,
            "item_name": inv.item.name if inv.item is not None else None,
            "category": inv.item.category if inv.item is not None else None,
            "rarity": inv.item.rarity if inv.item is not None else None,
            "is_shiny": inv.is_shiny,
            "is_equipped": inv.is_equipped,
            "quantity": inv.quantity,
            "acquired_via": inv.acquired_via,
            "acquired_at": _iso_datetime(inv.acquired_at),
        }
        for inv in inventory
    ]

    achievements_data = [
        {
            "achievement_id": ua.achievement_id,
            "code": ua.achievement.code if ua.achievement is not None else None,
            "name": ua.achievement.name if ua.achievement is not None else None,
            "branch": ua.achievement.branch if ua.achievement is not None else None,
            "icon_emoji": ua.achievement.icon_emoji if ua.achievement is not None else None,
            "reward_gems": ua.achievement.reward_gems if ua.achievement is not None else 0,
            "reward_coins": ua.achievement.reward_coins if ua.achievement is not None else 0,
            "reward_title_code": (
                ua.achievement.reward_title_code if ua.achievement is not None else None
            ),
            "unlocked_at": _iso_datetime(ua.unlocked_at),
            "evidence_snapshot": dict(ua.evidence_snapshot or {}),
        }
        for ua in user_achievements
    ]

    return {
        "metadata": {
            "format_version": "1.0",
            "app_name": APP_NAME,
            "app_version": APP_VERSION,
            "exported_at": exported_now.isoformat(),
            "exported_date": exported_now.date().isoformat(),
            "timezone": get_settings().app_timezone,
            "counts": {
                "subjects": len(subjects_data),
                "topics": len(topics_data),
                "sessions": len(sessions_data),
                "tags": len(tags_data),
                "wallet_balances": len(wallet_data["balances"]),
                "wallet_ledger": len(wallet_data["ledger"]),
                "inventory": len(inventory_data),
                "achievements": len(achievements_data),
            },
        },
        "subjects": subjects_data,
        "topics": topics_data,
        "sessions": sessions_data,
        "tags": tags_data,
        "profile": profile_data,
        "wallet": wallet_data,
        "inventory": inventory_data,
        "achievements": achievements_data,
    }


def export_full_backup_json(db: Session) -> tuple[bytes, str]:
    """Serializa el respaldo completo a JSON UTF-8 legible y devuelve `(bytes, filename)`."""
    payload = build_full_backup_payload(db)
    date_part = payload["metadata"]["exported_date"]
    filename = f"heurix_backup_{date_part}.json"
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    return serialized.encode("utf-8"), filename
