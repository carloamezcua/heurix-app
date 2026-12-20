"""Endpoints REST del Espejo Analítico Visual (/api/analytics)."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.domain import SubjectContext, TrackingMode
from app.schemas import AnalyticsSummaryResponse
from app.services import analytics_service
from app.services.analytics_service import AnalyticsFilters
from app.time_utils import now_local

router = APIRouter(prefix="/api/analytics", tags=["Analítica"])


@router.get("/summary", response_model=AnalyticsSummaryResponse)
def get_analytics_summary(
    subject_id: int | None = Query(default=None, ge=1),
    context: SubjectContext | None = Query(default=None),
    tracking_mode: TrackingMode | None = Query(default=None),
    tag: str | None = Query(default=None),
    exclude_tag: str | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    db: Session = Depends(get_db),
) -> AnalyticsSummaryResponse:
    """Devuelve KPIs globales, series de Estudio y series de Trabajo (sin duplicación)."""
    filters = AnalyticsFilters(
        subject_id=subject_id,
        context=context,
        tracking_mode=tracking_mode,
        tag=tag,
        exclude_tag=exclude_tag,
        date_from=date_from,
        date_to=date_to,
    )
    return analytics_service.get_analytics_summary(db, filters, now_ref=now_local())
