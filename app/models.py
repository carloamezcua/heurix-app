"""Modelos ORM relacionales para Heurix (PostgreSQL 16).

Tablas normalizadas gestionadas con Alembic:
- subjects (espacios en modo `study` o `work`)
- topics (temas/hitos con auto-referencia `parent_topic_id` y columnas DSR)
- study_sessions (sesiones de Estudio y Trabajo con JSONB y dimensiones cognitivas)
- session_applied_topics (puente N:M para Transferencia Aplicada)
- tags y session_tags (etiquetas transversales `#tags`)
- user_profile, wallet_balances, currency_ledger, cosmetic_items,
  user_inventory, achievements, user_achievements (gamificación ética HU-010)
"""

from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Subject(Base):
    __tablename__ = "subjects"
    __table_args__ = (
        CheckConstraint("weekly_goal_hours > 0", name="ck_subjects_weekly_goal_hours_pos"),
        CheckConstraint(
            "tracking_mode IN ('study', 'work')",
            name="ck_subjects_tracking_mode",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    context: Mapped[str] = mapped_column(String(40), nullable=False)
    tracking_mode: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="study",
        server_default=text("'study'"),
    )
    color: Mapped[str] = mapped_column(
        String(7),
        nullable=False,
        default="#6366f1",
        server_default=text("'#6366f1'"),
    )
    weekly_goal_hours: Mapped[float] = mapped_column(
        Numeric(5, 2, asdecimal=False),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    topics: Mapped[list[Topic]] = relationship(
        back_populates="subject",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    sessions: Mapped[list[StudySession]] = relationship(
        back_populates="subject",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Topic(Base):
    __tablename__ = "topics"
    __table_args__ = (
        UniqueConstraint("subject_id", "name", name="uq_topics_subject_id_name"),
        CheckConstraint(
            "parent_topic_id IS NULL OR parent_topic_id <> id",
            name="ck_topics_not_self_parent",
        ),
        CheckConstraint("estimated_stability_days > 0", name="ck_topics_stability_pos"),
        CheckConstraint(
            "empirical_difficulty >= 0 AND empirical_difficulty <= 1",
            name="ck_topics_difficulty_range",
        ),
        CheckConstraint("review_count >= 0", name="ck_topics_review_count_nonneg"),
        CheckConstraint("mastery_xp >= 0", name="ck_topics_mastery_xp_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    parent_topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    merged_aliases: Mapped[list[str]] = mapped_column(
        JSONB,
        nullable=False,
        default=list,
        server_default=text("'[]'::jsonb"),
    )
    target_exam_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    last_reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    estimated_stability_days: Mapped[float] = mapped_column(
        Numeric(7, 2, asdecimal=False),
        nullable=False,
        default=2.0,
        server_default=text("2.0"),
    )
    empirical_difficulty: Mapped[float] = mapped_column(
        Numeric(4, 2, asdecimal=False),
        nullable=False,
        default=0.50,
        server_default=text("0.50"),
    )
    review_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    mastery_xp: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    mastery_tier: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="Sin_Iniciar",
        server_default=text("'Sin_Iniciar'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    subject: Mapped[Subject] = relationship(back_populates="topics")
    parent_topic: Mapped[Topic | None] = relationship(
        remote_side=[id],
        back_populates="child_topics",
    )
    child_topics: Mapped[list[Topic]] = relationship(
        back_populates="parent_topic",
        passive_deletes=True,
    )
    sessions: Mapped[list[StudySession]] = relationship(
        back_populates="topic",
        passive_deletes=True,
    )
    applied_in_sessions: Mapped[list[SessionAppliedTopic]] = relationship(
        back_populates="topic",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class StudySession(Base):
    __tablename__ = "study_sessions"
    __table_args__ = (
        CheckConstraint("duration_minutes > 0", name="ck_sessions_duration_pos"),
        CheckConstraint("breaks_taken >= 0", name="ck_sessions_breaks_nonneg"),
        CheckConstraint(
            "break_minutes IS NULL OR break_minutes >= 0",
            name="ck_sessions_break_minutes_nonneg",
        ),
        CheckConstraint(
            "paused_minutes IS NULL OR paused_minutes >= 0",
            name="ck_sessions_paused_minutes_nonneg",
        ),
        CheckConstraint(
            "pause_events IS NULL OR jsonb_typeof(pause_events) = 'array'",
            name="ck_sessions_pause_events_array",
        ),
        CheckConstraint("interruptions_count >= 0", name="ck_sessions_interruptions_nonneg"),
        CheckConstraint(
            "energy_level >= 1 AND energy_level <= 5",
            name="ck_sessions_energy_range",
        ),
        CheckConstraint(
            "post_energy_level IS NULL OR (post_energy_level >= 1 AND post_energy_level <= 5)",
            name="ck_sessions_post_energy_range",
        ),
        CheckConstraint(
            "work_block_type IS NULL OR work_block_type IN ('profundo', 'fragmentado', 'superficial')",
            name="ck_sessions_work_block_type",
        ),
        CheckConstraint(
            "ai_delegation_level >= 0 AND ai_delegation_level <= 3",
            name="ck_sessions_ai_level_range",
        ),
        CheckConstraint(
            "ai_design_mode IS NULL OR ai_design_mode IN ("
            "'sin_ia', 'tutor_andamiaje', 'co_disenador', "
            "'evaluador_socratico', 'generacion_automatica')",
            name="ck_sessions_ai_design_mode",
        ),
        CheckConstraint(
            "processing_modality IS NULL OR processing_modality IN ("
            "'extraccion_esforzada', 'reconocimiento_fluido', 'copia_pasiva')",
            name="ck_sessions_processing_modality",
        ),
        CheckConstraint(
            "same_topic_daily_block_index >= 1",
            name="ck_sessions_block_index_pos",
        ),
        CheckConstraint("avatar_xp_earned >= 0", name="ck_sessions_avatar_xp_nonneg"),
        CheckConstraint("mastery_xp_earned >= 0", name="ck_sessions_mastery_xp_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    subject_id: Mapped[int] = mapped_column(
        ForeignKey("subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    topic_id: Mapped[int | None] = mapped_column(
        ForeignKey("topics.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    session_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    actual_end_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    duration_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    time_slot: Mapped[str] = mapped_column(String(20), nullable=False)
    timer_mode: Mapped[str] = mapped_column(String(30), nullable=False)
    breaks_taken: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    break_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    paused_minutes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    pause_events: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSONB(none_as_null=True),
        nullable=True,
    )
    interruptions_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    energy_level: Mapped[int] = mapped_column(Integer, nullable=False)
    post_energy_level: Mapped[int | None] = mapped_column(Integer, nullable=True)
    work_block_type: Mapped[str | None] = mapped_column(String(20), nullable=True)
    delayed_recall_check: Mapped[str | None] = mapped_column(String(20), nullable=True)
    days_since_last_touch: Mapped[float | None] = mapped_column(
        Numeric(7, 2, asdecimal=False),
        nullable=True,
    )
    was_in_optimal_window: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    activities: Mapped[list[str]] = mapped_column(JSONB, nullable=False)
    medium: Mapped[str | None] = mapped_column(String(30), nullable=True)
    ai_delegation_level: Mapped[int] = mapped_column(Integer, nullable=False)
    ai_design_mode: Mapped[str | None] = mapped_column(String(30), nullable=True)
    processing_modality: Mapped[str | None] = mapped_column(String(30), nullable=True)
    perceived_effort: Mapped[str] = mapped_column(String(20), nullable=False)
    daily_sequence_type: Mapped[str] = mapped_column(String(35), nullable=False)
    same_topic_daily_block_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    progress_layer: Mapped[str] = mapped_column(String(35), nullable=False)
    avatar_xp_earned: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    mastery_xp_earned: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    experimental_modules: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    subject: Mapped[Subject] = relationship(back_populates="sessions")
    topic: Mapped[Topic | None] = relationship(back_populates="sessions")
    applied_topics: Mapped[list[SessionAppliedTopic]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    session_tags: Mapped[list[SessionTag]] = relationship(
        back_populates="session",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class SessionAppliedTopic(Base):
    __tablename__ = "session_applied_topics"

    session_id: Mapped[int] = mapped_column(
        ForeignKey("study_sessions.id", ondelete="CASCADE"),
        primary_key=True,
    )
    topic_id: Mapped[int] = mapped_column(
        ForeignKey("topics.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )

    session: Mapped[StudySession] = relationship(back_populates="applied_topics")
    topic: Mapped[Topic] = relationship(back_populates="applied_in_sessions")


class Tag(Base):
    __tablename__ = "tags"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(60), nullable=False)
    slug: Mapped[str] = mapped_column(String(60), unique=True, nullable=False, index=True)
    color: Mapped[str] = mapped_column(
        String(7),
        nullable=False,
        default="#7aa2f7",
        server_default=text("'#7aa2f7'"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    session_links: Mapped[list[SessionTag]] = relationship(
        back_populates="tag",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class SessionTag(Base):
    __tablename__ = "session_tags"

    session_id: Mapped[int] = mapped_column(
        ForeignKey("study_sessions.id", ondelete="CASCADE"),
        primary_key=True,
    )
    tag_id: Mapped[int] = mapped_column(
        ForeignKey("tags.id", ondelete="CASCADE"),
        primary_key=True,
        index=True,
    )

    session: Mapped[StudySession] = relationship(back_populates="session_tags")
    tag: Mapped[Tag] = relationship(back_populates="session_links")


# ---------------------------------------------------------------------------
# Capa aditiva de Gamificación Ética y Economía RPG (HU-010, v2.0+)
# ---------------------------------------------------------------------------


class UserProfile(Base):
    __tablename__ = "user_profile"
    __table_args__ = (
        CheckConstraint("id = 1", name="ck_user_profile_singleton"),
        CheckConstraint(
            "weekly_days_goal >= 1 AND weekly_days_goal <= 7",
            name="ck_user_profile_weekly_days_goal",
        ),
        CheckConstraint("pity_counter >= 0", name="ck_user_profile_pity_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    display_name: Mapped[str] = mapped_column(
        String(80),
        nullable=False,
        default="Explorador",
        server_default=text("'Explorador'"),
    )
    active_title_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    active_ui_theme_code: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="tokyo_night",
        server_default=text("'tokyo_night'"),
    )
    active_emblem_code: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        default="emblem_brain",
        server_default=text("'emblem_brain'"),
    )
    weekly_days_goal: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=4,
        server_default=text("4"),
    )
    minimal_mode: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    pity_counter: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    history_synced_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )


class WalletBalance(Base):
    __tablename__ = "wallet_balances"
    __table_args__ = (
        CheckConstraint("balance >= 0", name="ck_wallet_balances_balance_nonneg"),
        CheckConstraint("lifetime_earned >= 0", name="ck_wallet_balances_lifetime_nonneg"),
    )

    currency_code: Mapped[str] = mapped_column(String(32), primary_key=True)
    balance: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    lifetime_earned: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    ledger_entries: Mapped[list[CurrencyLedger]] = relationship(
        back_populates="wallet",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class CurrencyLedger(Base):
    __tablename__ = "currency_ledger"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_currency_ledger_idempotency_key"),
        CheckConstraint("delta <> 0", name="ck_currency_ledger_delta_nonzero"),
        CheckConstraint("balance_after >= 0", name="ck_currency_ledger_balance_after_nonneg"),
        CheckConstraint(
            "source_type IN ('session_daily', 'achievement', 'weekly_goal', "
            "'level_milestone', 'shop_purchase', 'adjustment')",
            name="ck_currency_ledger_source_type",
        ),
        Index("ix_currency_ledger_source_ref", "currency_code", "source_type", "reference_key"),
        Index("ix_currency_ledger_created_at", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    currency_code: Mapped[str] = mapped_column(
        String(32),
        ForeignKey("wallet_balances.currency_code", ondelete="CASCADE"),
        nullable=False,
    )
    delta: Mapped[int] = mapped_column(Integer, nullable=False)
    balance_after: Mapped[int] = mapped_column(Integer, nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False)
    reference_key: Mapped[str] = mapped_column(String(120), nullable=False)
    idempotency_key: Mapped[str | None] = mapped_column(String(160), nullable=True)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    wallet: Mapped[WalletBalance] = relationship(back_populates="ledger_entries")


class CosmeticItem(Base):
    __tablename__ = "cosmetic_items"
    __table_args__ = (
        UniqueConstraint("code", name="uq_cosmetic_items_code"),
        CheckConstraint(
            "category IN ('ui_theme', 'title', 'emoji_badge', 'chart_palette', "
            "'pomodoro_sound', 'hat', 'outfit', 'accessory', 'desk_pet', 'frame')",
            name="ck_cosmetic_items_category",
        ),
        CheckConstraint(
            "rarity IN ('comun', 'raro', 'epico', 'legendario')",
            name="ck_cosmetic_items_rarity",
        ),
        CheckConstraint(
            "unlock_source IN ('default', 'shop', 'achievement', 'chest_v21')",
            name="ck_cosmetic_items_unlock_source",
        ),
        CheckConstraint("price IS NULL OR price >= 0", name="ck_cosmetic_items_price_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    rarity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="comun",
        server_default=text("'comun'"),
    )
    currency_code: Mapped[str | None] = mapped_column(String(32), nullable=True)
    price: Mapped[int | None] = mapped_column(Integer, nullable=True)
    unlock_source: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="shop",
        server_default=text("'shop'"),
    )
    icon_emoji: Mapped[str | None] = mapped_column(String(16), nullable=True)
    payload_json: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    inventory_entries: Mapped[list[UserInventory]] = relationship(
        back_populates="item",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class UserInventory(Base):
    __tablename__ = "user_inventory"
    __table_args__ = (
        UniqueConstraint("item_id", "is_shiny", name="uq_user_inventory_item_shiny"),
        CheckConstraint("quantity >= 1", name="ck_user_inventory_quantity_pos"),
        CheckConstraint(
            "acquired_via IN ('default', 'shop', 'achievement', 'chest_v21')",
            name="ck_user_inventory_acquired_via",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    item_id: Mapped[int] = mapped_column(
        ForeignKey("cosmetic_items.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_shiny: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    is_equipped: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )
    quantity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default=text("1"),
    )
    acquired_via: Mapped[str] = mapped_column(
        String(24),
        nullable=False,
        default="shop",
        server_default=text("'shop'"),
    )
    acquired_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    item: Mapped[CosmeticItem] = relationship(back_populates="inventory_entries")


class Achievement(Base):
    __tablename__ = "achievements"
    __table_args__ = (
        UniqueConstraint("code", name="uq_achievements_code"),
        CheckConstraint(
            "branch IN ('study', 'work', 'rare')",
            name="ck_achievements_branch",
        ),
        CheckConstraint("target_value > 0", name="ck_achievements_target_pos"),
        CheckConstraint("reward_gems >= 0", name="ck_achievements_reward_gems_nonneg"),
        CheckConstraint("reward_coins >= 0", name="ck_achievements_reward_coins_nonneg"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    branch: Mapped[str] = mapped_column(String(20), nullable=False)
    icon_emoji: Mapped[str] = mapped_column(String(16), nullable=False)
    target_value: Mapped[int] = mapped_column(Integer, nullable=False)
    unit_label: Mapped[str] = mapped_column(String(40), nullable=False)
    reward_gems: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    reward_coins: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    reward_title_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default=text("0"),
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default=text("true"),
    )

    user_unlock: Mapped[UserAchievement | None] = relationship(
        back_populates="achievement",
        cascade="all, delete-orphan",
        passive_deletes=True,
        uselist=False,
    )


class UserAchievement(Base):
    __tablename__ = "user_achievements"

    achievement_id: Mapped[int] = mapped_column(
        ForeignKey("achievements.id", ondelete="CASCADE"),
        primary_key=True,
    )
    unlocked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    evidence_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
        server_default=text("'{}'::jsonb"),
    )

    achievement: Mapped[Achievement] = relationship(back_populates="user_unlock")
