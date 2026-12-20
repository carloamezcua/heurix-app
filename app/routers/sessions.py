"""Endpoints REST para Sesiones (Estudio y Trabajo), previsualización y exportación CSV."""

from __future__ import annotations

from datetime import date

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.domain import ProgressLayer, StudyMedium, SubjectContext, TrackingMode
from app.schemas import (
    LatestSessionNoteResponse,
    SessionCreate,
    SessionPreviewRequest,
    SessionPreviewResponse,
    SessionResponse,
    SessionsSummaryResponse,
    SessionUpdate,
)
from app.services import backup_service, session_service
from app.services.session_service import SessionFilters

router = APIRouter(prefix="/api/sessions", tags=["Sesiones"])


@router.get("", response_model=list[SessionResponse])
def list_sessions(
    subject_id: int | None = Query(default=None, ge=1),
    topic_id: int | None = Query(default=None, ge=1),
    context: SubjectContext | None = Query(default=None),
    tracking_mode: TrackingMode | None = Query(default=None),
    tag: str | None = Query(default=None),
    exclude_tag: str | None = Query(default=None),
    ai_delegation_level: int | None = Query(default=None, ge=0, le=3),
    medium: StudyMedium | None = Query(default=None),
    progress_layer: ProgressLayer | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    search: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[SessionResponse]:
    """Lista sesiones ordenadas descendentemente con filtros y paginación opcional."""
    filters = SessionFilters(
        subject_id=subject_id,
        topic_id=topic_id,
        context=context,
        tracking_mode=tracking_mode,
        tag=tag,
        exclude_tag=exclude_tag,
        ai_delegation_level=ai_delegation_level,
        medium=medium,
        progress_layer=progress_layer,
        date_from=date_from,
        date_to=date_to,
        search=search,
        limit=limit,
        offset=offset,
    )
    return session_service.list_sessions(db, filters)


@router.get("/summary", response_model=SessionsSummaryResponse)
def get_sessions_summary(
    subject_id: int | None = Query(default=None, ge=1),
    topic_id: int | None = Query(default=None, ge=1),
    context: SubjectContext | None = Query(default=None),
    tracking_mode: TrackingMode | None = Query(default=None),
    tag: str | None = Query(default=None),
    exclude_tag: str | None = Query(default=None),
    ai_delegation_level: int | None = Query(default=None, ge=0, le=3),
    medium: StudyMedium | None = Query(default=None),
    progress_layer: ProgressLayer | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> SessionsSummaryResponse:
    """Devuelve resumen filtrable de sesiones, bloques encadenados y promedios de foco."""
    filters = SessionFilters(
        subject_id=subject_id,
        topic_id=topic_id,
        context=context,
        tracking_mode=tracking_mode,
        tag=tag,
        exclude_tag=exclude_tag,
        ai_delegation_level=ai_delegation_level,
        medium=medium,
        progress_layer=progress_layer,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    return session_service.get_sessions_summary(db, filters)


@router.get("/latest-note", response_model=LatestSessionNoteResponse)
def get_latest_session_note(
    subject_id: int = Query(..., ge=1),
    topic_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
) -> LatestSessionNoteResponse:
    """Devuelve la última nota no vacía del tema (o del espacio si no hay tema)."""
    return session_service.get_latest_session_note(
        db,
        subject_id=subject_id,
        topic_id=topic_id,
    )


@router.post("/preview", response_model=SessionPreviewResponse)
def preview_session(
    payload: SessionPreviewRequest,
    db: Session = Depends(get_db),
) -> SessionPreviewResponse:
    """Calcula derivados de dominio y XP sin persistir en PostgreSQL."""
    return session_service.preview_session(db, payload)


@router.get("/export/csv")
def export_sessions_csv(
    subject_id: int | None = Query(default=None, ge=1),
    topic_id: int | None = Query(default=None, ge=1),
    context: SubjectContext | None = Query(default=None),
    tracking_mode: TrackingMode | None = Query(default=None),
    tag: str | None = Query(default=None),
    exclude_tag: str | None = Query(default=None),
    ai_delegation_level: int | None = Query(default=None, ge=0, le=3),
    medium: StudyMedium | None = Query(default=None),
    progress_layer: ProgressLayer | None = Query(default=None),
    date_from: date | None = Query(default=None),
    date_to: date | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> Response:
    """Exporta sesiones filtradas en CSV UTF-8 con BOM compatible con Excel."""
    filters = SessionFilters(
        subject_id=subject_id,
        topic_id=topic_id,
        context=context,
        tracking_mode=tracking_mode,
        tag=tag,
        exclude_tag=exclude_tag,
        ai_delegation_level=ai_delegation_level,
        medium=medium,
        progress_layer=progress_layer,
        date_from=date_from,
        date_to=date_to,
        search=search,
    )
    csv_bytes = session_service.export_sessions_csv(db, filters)
    return Response(
        content=csv_bytes,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="heurix_sessions.csv"'},
    )


@router.get("/export/backup")
def export_full_backup(db: Session = Depends(get_db)) -> Response:
    """Descarga un snapshot JSON completo con metadatos, historial, etiquetas y perfil RPG."""
    backup_bytes, filename = backup_service.export_full_backup_json(db)
    return Response(
        content=backup_bytes,
        media_type="application/json; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("", response_model=SessionResponse, status_code=status.HTTP_201_CREATED)
def create_session(payload: SessionCreate, db: Session = Depends(get_db)) -> SessionResponse:
    """Registra una sesión (Estudio o Trabajo) en una transacción ACID con recálculo cronológico."""
    return session_service.create_session(db, payload)


@router.get("/{session_id}", response_model=SessionResponse)
def get_session(session_id: int, db: Session = Depends(get_db)) -> SessionResponse:
    """Obtiene una sesión enriquecida con materia, tema y transferencias."""
    return session_service.get_session(db, session_id)


@router.put("/{session_id}", response_model=SessionResponse)
def update_session(
    session_id: int,
    payload: SessionUpdate,
    db: Session = Depends(get_db),
) -> SessionResponse:
    """Edita una sesión existente y recalcula todos los valores derivados."""
    return session_service.update_session(db, session_id, payload)


@router.delete("/{session_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_session(session_id: int, db: Session = Depends(get_db)) -> Response:
    """Elimina una sesión y recalcula de forma consistente el día y estado DSR/XP afectado."""
    session_service.delete_session(db, session_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
