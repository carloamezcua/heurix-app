"""Esquema relacional aditivo para Gamificación Ética y Economía RPG (HU-010, v2.0 MVP).

Revision ID: 0005_gamification_mvp
Revises: 0004_cognitive_debt_dimensions
Create Date: 2026-12-12
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0005_gamification_mvp"
down_revision: str | Sequence[str] | None = "0004_cognitive_debt_dimensions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_profile",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "display_name",
            sa.String(length=80),
            server_default=sa.text("'Explorador'"),
            nullable=False,
        ),
        sa.Column("active_title_code", sa.String(length=64), nullable=True),
        sa.Column(
            "active_ui_theme_code",
            sa.String(length=64),
            server_default=sa.text("'tokyo_night'"),
            nullable=False,
        ),
        sa.Column(
            "active_emblem_code",
            sa.String(length=64),
            server_default=sa.text("'emblem_brain'"),
            nullable=False,
        ),
        sa.Column(
            "weekly_days_goal",
            sa.Integer(),
            server_default=sa.text("4"),
            nullable=False,
        ),
        sa.Column(
            "minimal_mode",
            sa.Boolean(),
            server_default=sa.text("false"),
            nullable=False,
        ),
        sa.Column(
            "pity_counter",
            sa.Integer(),
            server_default=sa.text("0"),
            nullable=False,
        ),
        sa.Column("history_synced_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("id = 1", name="ck_user_profile_singleton"),
        sa.CheckConstraint(
            "weekly_days_goal >= 1 AND weekly_days_goal <= 7",
            name="ck_user_profile_weekly_days_goal",
        ),
        sa.CheckConstraint("pity_counter >= 0", name="ck_user_profile_pity_nonneg"),
        sa.PrimaryKeyConstraint("id"),
    )

    op.create_table(
        "wallet_balances",
        sa.Column("currency_code", sa.String(length=32), nullable=False),
        sa.Column("balance", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("lifetime_earned", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("balance >= 0", name="ck_wallet_balances_balance_nonneg"),
        sa.CheckConstraint("lifetime_earned >= 0", name="ck_wallet_balances_lifetime_nonneg"),
        sa.PrimaryKeyConstraint("currency_code"),
    )

    op.create_table(
        "currency_ledger",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("currency_code", sa.String(length=32), nullable=False),
        sa.Column("delta", sa.Integer(), nullable=False),
        sa.Column("balance_after", sa.Integer(), nullable=False),
        sa.Column("source_type", sa.String(length=32), nullable=False),
        sa.Column("reference_key", sa.String(length=120), nullable=False),
        sa.Column("idempotency_key", sa.String(length=160), nullable=True),
        sa.Column(
            "metadata_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("delta <> 0", name="ck_currency_ledger_delta_nonzero"),
        sa.CheckConstraint("balance_after >= 0", name="ck_currency_ledger_balance_after_nonneg"),
        sa.CheckConstraint(
            "source_type IN ('session_daily', 'achievement', 'weekly_goal', "
            "'level_milestone', 'shop_purchase', 'adjustment')",
            name="ck_currency_ledger_source_type",
        ),
        sa.ForeignKeyConstraint(
            ["currency_code"],
            ["wallet_balances.currency_code"],
            ondelete="CASCADE",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key", name="uq_currency_ledger_idempotency_key"),
    )
    op.create_index(
        "ix_currency_ledger_source_ref",
        "currency_ledger",
        ["currency_code", "source_type", "reference_key"],
        unique=False,
    )
    op.create_index(
        "ix_currency_ledger_created_at",
        "currency_ledger",
        ["created_at"],
        unique=False,
    )

    op.create_table(
        "cosmetic_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column(
            "rarity",
            sa.String(length=20),
            server_default=sa.text("'comun'"),
            nullable=False,
        ),
        sa.Column("currency_code", sa.String(length=32), nullable=True),
        sa.Column("price", sa.Integer(), nullable=True),
        sa.Column(
            "unlock_source",
            sa.String(length=24),
            server_default=sa.text("'shop'"),
            nullable=False,
        ),
        sa.Column("icon_emoji", sa.String(length=16), nullable=True),
        sa.Column(
            "payload_json",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.CheckConstraint(
            "category IN ('ui_theme', 'title', 'emoji_badge', 'chart_palette', "
            "'pomodoro_sound', 'hat', 'outfit', 'accessory', 'desk_pet', 'frame')",
            name="ck_cosmetic_items_category",
        ),
        sa.CheckConstraint(
            "rarity IN ('comun', 'raro', 'epico', 'legendario')",
            name="ck_cosmetic_items_rarity",
        ),
        sa.CheckConstraint(
            "unlock_source IN ('default', 'shop', 'achievement', 'chest_v21')",
            name="ck_cosmetic_items_unlock_source",
        ),
        sa.CheckConstraint("price IS NULL OR price >= 0", name="ck_cosmetic_items_price_nonneg"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_cosmetic_items_code"),
    )

    op.create_table(
        "user_inventory",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("item_id", sa.Integer(), nullable=False),
        sa.Column("is_shiny", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("is_equipped", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("quantity", sa.Integer(), server_default=sa.text("1"), nullable=False),
        sa.Column(
            "acquired_via",
            sa.String(length=24),
            server_default=sa.text("'shop'"),
            nullable=False,
        ),
        sa.Column(
            "acquired_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.CheckConstraint("quantity >= 1", name="ck_user_inventory_quantity_pos"),
        sa.CheckConstraint(
            "acquired_via IN ('default', 'shop', 'achievement', 'chest_v21')",
            name="ck_user_inventory_acquired_via",
        ),
        sa.ForeignKeyConstraint(["item_id"], ["cosmetic_items.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("item_id", "is_shiny", name="uq_user_inventory_item_shiny"),
    )
    op.create_index("ix_user_inventory_item_id", "user_inventory", ["item_id"], unique=False)

    op.create_table(
        "achievements",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=64), nullable=False),
        sa.Column("name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("branch", sa.String(length=20), nullable=False),
        sa.Column("icon_emoji", sa.String(length=16), nullable=False),
        sa.Column("target_value", sa.Integer(), nullable=False),
        sa.Column("unit_label", sa.String(length=40), nullable=False),
        sa.Column("reward_gems", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("reward_coins", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("reward_title_code", sa.String(length=64), nullable=True),
        sa.Column("sort_order", sa.Integer(), server_default=sa.text("0"), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.CheckConstraint("branch IN ('study', 'work', 'rare')", name="ck_achievements_branch"),
        sa.CheckConstraint("target_value > 0", name="ck_achievements_target_pos"),
        sa.CheckConstraint("reward_gems >= 0", name="ck_achievements_reward_gems_nonneg"),
        sa.CheckConstraint("reward_coins >= 0", name="ck_achievements_reward_coins_nonneg"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_achievements_code"),
    )

    op.create_table(
        "user_achievements",
        sa.Column("achievement_id", sa.Integer(), nullable=False),
        sa.Column(
            "unlocked_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "evidence_snapshot",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["achievement_id"], ["achievements.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("achievement_id"),
    )


def downgrade() -> None:
    op.drop_table("user_achievements")
    op.drop_table("achievements")
    op.drop_index("ix_user_inventory_item_id", table_name="user_inventory")
    op.drop_table("user_inventory")
    op.drop_table("cosmetic_items")
    op.drop_index("ix_currency_ledger_created_at", table_name="currency_ledger")
    op.drop_index("ix_currency_ledger_source_ref", table_name="currency_ledger")
    op.drop_table("currency_ledger")
    op.drop_table("wallet_balances")
    op.drop_table("user_profile")
