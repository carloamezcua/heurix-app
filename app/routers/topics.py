"""Endpoints REST para gestión de Temas / Hitos, estado de recuerdo y fusión."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import (
    TopicCreate,
    TopicMergeRequest,
    TopicRecallStatusResponse,
    TopicResponse,
    TopicUpdate,
)
from app.services import topic_service

router = APIRouter(prefix="/api/topics", tags=["Temas"])


@router.get("", response_model=list[TopicResponse])
def list_topics(
    subject_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
) -> list[TopicResponse]:
    """Lista temas (opcionalmente filtrados por materia) con métricas DSR en vivo."""
    return topic_service.list_topics(db, subject_id=subject_id)


@router.post("", response_model=TopicResponse, status_code=status.HTTP_201_CREATED)
def create_topic(payload: TopicCreate, db: Session = Depends(get_db)) -> TopicResponse:
    """Crea un nuevo tema dentro de una materia existente."""
    return topic_service.create_topic(db, payload)


@router.get("/{topic_id}", response_model=TopicResponse)
def get_topic(topic_id: int, db: Session = Depends(get_db)) -> TopicResponse:
    """Obtiene el detalle de un tema con estado DSR, alias y transferencias."""
    return topic_service.get_topic(db, topic_id)


@router.put("/{topic_id}", response_model=TopicResponse)
def update_topic(
    topic_id: int,
    payload: TopicUpdate,
    db: Session = Depends(get_db),
) -> TopicResponse:
    """Actualiza nombre, tema padre (sin ciclos) o fecha objetivo del tema."""
    return topic_service.update_topic(db, topic_id, payload)


@router.delete("/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(topic_id: int, db: Session = Depends(get_db)) -> Response:
    """Elimina un tema conservando el historial de sesiones (topic_id pasa a NULL)."""
    topic_service.delete_topic(db, topic_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{topic_id}/recall-status", response_model=TopicRecallStatusResponse)
def get_topic_recall_status(
    topic_id: int,
    db: Session = Depends(get_db),
) -> TopicRecallStatusResponse:
    """Evalúa si procede mostrar el micro-chequeo de 30 s al iniciar una sesión."""
    return topic_service.get_topic_recall_status(db, topic_id)


@router.post("/{topic_id}/merge", response_model=TopicResponse)
def merge_topics(
    topic_id: int,
    payload: TopicMergeRequest,
    db: Session = Depends(get_db),
) -> TopicResponse:
    """Fusiona source_topic_id dentro de topic_id en una sola transacción ACID."""
    return topic_service.merge_topics(
        db,
        target_topic_id=topic_id,
        source_topic_id=payload.source_topic_id,
    )
