"""Endpoints REST para Perfil RPG, Logros, Tienda, Inventario y Ledger (HU-010)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    AchievementItemResponse,
    ProfileSummaryResponse,
    ProfileUpdateRequest,
    ShopCatalogResponse,
    WalletLedgerEntryResponse,
)
from app.services import gamification_service

router = APIRouter(prefix="/api", tags=["Gamificación"])


@router.get("/profile", response_model=ProfileSummaryResponse)
def get_profile(db: Session = Depends(get_db)) -> ProfileSummaryResponse:
    """Devuelve ficha RPG (Global + Estudio + Trabajo), billeteras, ritmo e ítems activos."""
    return gamification_service.get_profile_summary(db)


@router.put("/profile", response_model=ProfileSummaryResponse)
def update_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
) -> ProfileSummaryResponse:
    """Actualiza nombre visible, meta semanal flexible (1..7) y Modo Sobrio."""
    return gamification_service.update_profile(db, payload)


@router.get("/achievements", response_model=list[AchievementItemResponse])
def list_achievements(db: Session = Depends(get_db)) -> list[AchievementItemResponse]:
    """Lista los 12 logros duales con progreso actual y estado de desbloqueo."""
    return gamification_service.list_achievements(db)


@router.get("/shop", response_model=ShopCatalogResponse)
def list_shop(db: Session = Depends(get_db)) -> ShopCatalogResponse:
    """Lista catálogo unificado de Tienda e Inventario con estado de compra y equipado."""
    return gamification_service.list_shop_and_inventory(db)


@router.post(
    "/shop/{item_code}/buy",
    response_model=ShopCatalogResponse,
    status_code=status.HTTP_201_CREATED,
)
def buy_cosmetic(
    item_code: str,
    db: Session = Depends(get_db),
) -> ShopCatalogResponse:
    """Compra un cosmético de tienda verificando saldo y duplicados en transacción ACID."""
    return gamification_service.buy_cosmetic_item(db, item_code)


@router.post("/inventory/{item_code}/equip", response_model=ProfileSummaryResponse)
def equip_cosmetic(
    item_code: str,
    db: Session = Depends(get_db),
) -> ProfileSummaryResponse:
    """Equipa un cosmético poseído reemplazando el activo previo de su categoría."""
    return gamification_service.equip_cosmetic_item(db, item_code)


@router.get("/wallet/ledger", response_model=list[WalletLedgerEntryResponse])
def list_wallet_ledger(
    limit: int = Query(default=30, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[WalletLedgerEntryResponse]:
    """Devuelve movimientos recientes de monedas y gemas."""
    return gamification_service.list_wallet_ledger(db, limit=limit)
