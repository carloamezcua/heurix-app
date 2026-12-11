"""Endpoints REST para gestión de Temas / Hitos, estado de recuerdo y fusión."""

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.domain import (
    MasteryTier,
    SubjectContext,
    TrackingMode,
    calculate_retrievability,
    determine_mastery_tier,
    is_in_optimal_window,
    should_prompt_recall_check,
)
from app.models import SessionAppliedTopic, StudySession, Subject, Topic
from app.schemas import (
    TopicCreate,
    TopicMergeRequest,
    TopicRecallStatusResponse,
    TopicResponse,
    TopicUpdate,
)

router = APIRouter(prefix="/api/topics", tags=["Temas"])


def _normalize_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def compute_topic_live_metrics(
    topic: Topic,
    reference_dt: datetime | None = None,
) -> tuple[float | None, float | None, bool]:
    """Calcula delta_t en días, accesibilidad R (%) y si está en ventana óptima."""
    now_utc = _normalize_utc(reference_dt) if reference_dt is not None else datetime.now(timezone.utc)
    assert now_utc is not None

    if topic.subject is not None and topic.subject.tracking_mode == TrackingMode.WORK.value:
        return None, None, False

    last_reviewed = _normalize_utc(topic.last_reviewed_at)
    if last_reviewed is None:
        return None, None, False

    delta_days = max(0.0, round((now_utc - last_reviewed).total_seconds() / 86400.0, 2))
    retrievability = calculate_retrievability(delta_days, topic.estimated_stability_days)
    retrievability_pct = round(retrievability * 100.0, 1)
    in_optimal = is_in_optimal_window(
        days_since_last_touch=delta_days,
        stability_days=topic.estimated_stability_days,
        target_exam_date=topic.target_exam_date,
        reference_date=now_utc.date(),
    )
    return delta_days, retrievability_pct, in_optimal


def build_topic_response(
    topic: Topic,
    applied_sessions_count: int = 0,
    reference_dt: datetime | None = None,
) -> TopicResponse:
    """Construye la respuesta enriquecida de un tema con métricas DSR en vivo."""
    days_since, retrievability_pct, in_optimal = compute_topic_live_metrics(topic, reference_dt)
    subject = topic.subject
    return TopicResponse(
        id=topic.id,
        subject_id=topic.subject_id,
        subject_name=subject.name if subject is not None else None,
        subject_context=SubjectContext(subject.context) if subject is not None else None,
        subject_tracking_mode=(
            TrackingMode(subject.tracking_mode) if subject is not None else None
        ),
        subject_color=subject.color if subject is not None else None,
        name=topic.name,
        parent_topic_id=topic.parent_topic_id,
        merged_aliases=list(topic.merged_aliases or []),
        target_exam_date=topic.target_exam_date,
        last_reviewed_at=topic.last_reviewed_at,
        estimated_stability_days=topic.estimated_stability_days,
        empirical_difficulty=topic.empirical_difficulty,
        review_count=topic.review_count,
        mastery_xp=topic.mastery_xp,
        mastery_tier=MasteryTier(topic.mastery_tier),
        days_since_last_touch=days_since,
        retrievability_pct=retrievability_pct,
        in_optimal_window=in_optimal,
        applied_sessions_count=applied_sessions_count,
        created_at=topic.created_at,
    )


def _validate_parent_topic(
    db: Session,
    subject_id: int,
    parent_topic_id: int,
    current_topic_id: int | None = None,
) -> Topic:
    """Verifica que el tema padre exista, sea de la misma materia y no genere ciclos."""
    if current_topic_id is not None and parent_topic_id == current_topic_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Un tema no puede ser padre de sí mismo.",
        )

    parent = db.get(Topic, parent_topic_id)
    if parent is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe el tema padre con id={parent_topic_id}.",
        )

    if parent.subject_id != subject_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El tema padre debe pertenecer a la misma materia.",
        )

    if current_topic_id is not None:
        visited: set[int] = {current_topic_id}
        cursor: Topic | None = parent
        while cursor is not None:
            if cursor.id in visited:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="La relación padre-hijo generaría un ciclo jerárquico.",
                )
            visited.add(cursor.id)
            cursor = db.get(Topic, cursor.parent_topic_id) if cursor.parent_topic_id is not None else None

    return parent


@router.get("", response_model=list[TopicResponse])
def list_topics(
    subject_id: int | None = Query(default=None, ge=1),
    db: Session = Depends(get_db),
) -> list[TopicResponse]:
    """Lista temas (opcionalmente filtrados por materia) con métricas DSR en vivo."""
    stmt = (
        select(Topic)
        .options(selectinload(Topic.subject))
        .order_by(Topic.subject_id.asc(), Topic.name.asc())
    )
    if subject_id is not None:
        stmt = stmt.where(Topic.subject_id == subject_id)

    topics = list(db.scalars(stmt).all())
    if not topics:
        return []

    topic_ids = [topic.id for topic in topics]
    applied_counts_rows = db.execute(
        select(SessionAppliedTopic.topic_id, func.count(SessionAppliedTopic.session_id))
        .where(SessionAppliedTopic.topic_id.in_(topic_ids))
        .group_by(SessionAppliedTopic.topic_id)
    ).all()
    applied_counts = {tid: int(cnt) for tid, cnt in applied_counts_rows}

    now_utc = datetime.now(timezone.utc)
    return [
        build_topic_response(
            topic,
            applied_sessions_count=applied_counts.get(topic.id, 0),
            reference_dt=now_utc,
        )
        for topic in topics
    ]


@router.post("", response_model=TopicResponse, status_code=status.HTTP_201_CREATED)
def create_topic(payload: TopicCreate, db: Session = Depends(get_db)) -> TopicResponse:
    """Crea un nuevo tema dentro de una materia existente."""
    subject = db.get(Subject, payload.subject_id)
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la materia con id={payload.subject_id}.",
        )

    if payload.parent_topic_id is not None:
        _validate_parent_topic(db, payload.subject_id, payload.parent_topic_id)

    topic = Topic(
        subject_id=payload.subject_id,
        name=payload.name,
        parent_topic_id=payload.parent_topic_id,
        target_exam_date=payload.target_exam_date,
    )
    db.add(topic)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un tema llamado '{payload.name}' en esta materia.",
        ) from exc

    db.refresh(topic)
    topic.subject = subject
    return build_topic_response(topic)


@router.get("/{topic_id}", response_model=TopicResponse)
def get_topic(topic_id: int, db: Session = Depends(get_db)) -> TopicResponse:
    """Obtiene el detalle de un tema con estado DSR, alias y transferencias."""
    topic = db.scalar(
        select(Topic).options(selectinload(Topic.subject)).where(Topic.id == topic_id)
    )
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe el tema con id={topic_id}.",
        )

    applied_count = (
        db.scalar(
            select(func.count(SessionAppliedTopic.session_id)).where(
                SessionAppliedTopic.topic_id == topic_id
            )
        )
        or 0
    )
    return build_topic_response(topic, applied_sessions_count=int(applied_count))


@router.put("/{topic_id}", response_model=TopicResponse)
def update_topic(
    topic_id: int,
    payload: TopicUpdate,
    db: Session = Depends(get_db),
) -> TopicResponse:
    """Actualiza nombre, tema padre (sin ciclos) o fecha objetivo del tema."""
    topic = db.scalar(
        select(Topic).options(selectinload(Topic.subject)).where(Topic.id == topic_id)
    )
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe el tema con id={topic_id}.",
        )

    if "name" in payload.model_fields_set and payload.name is not None:
        topic.name = payload.name

    if "parent_topic_id" in payload.model_fields_set:
        if payload.parent_topic_id is not None:
            _validate_parent_topic(
                db,
                subject_id=topic.subject_id,
                parent_topic_id=payload.parent_topic_id,
                current_topic_id=topic.id,
            )
        topic.parent_topic_id = payload.parent_topic_id

    if "target_exam_date" in payload.model_fields_set:
        topic.target_exam_date = payload.target_exam_date

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe un tema llamado '{topic.name}' en esta materia.",
        ) from exc

    db.refresh(topic)
    applied_count = (
        db.scalar(
            select(func.count(SessionAppliedTopic.session_id)).where(
                SessionAppliedTopic.topic_id == topic_id
            )
        )
        or 0
    )
    return build_topic_response(topic, applied_sessions_count=int(applied_count))


@router.delete("/{topic_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_topic(topic_id: int, db: Session = Depends(get_db)) -> Response:
    """Elimina un tema conservando el historial de sesiones (topic_id pasa a NULL)."""
    topic = db.get(Topic, topic_id)
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe el tema con id={topic_id}.",
        )

    db.delete(topic)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{topic_id}/recall-status", response_model=TopicRecallStatusResponse)
def get_topic_recall_status(
    topic_id: int,
    db: Session = Depends(get_db),
) -> TopicRecallStatusResponse:
    """Evalúa si procede mostrar el micro-chequeo de 30 s al iniciar una sesión."""
    topic = db.scalar(
        select(Topic).options(selectinload(Topic.subject)).where(Topic.id == topic_id)
    )
    if topic is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe el tema con id={topic_id}.",
        )

    days_since, retrievability_pct, in_optimal = compute_topic_live_metrics(topic)
    context = SubjectContext(topic.subject.context)
    tracking_mode = TrackingMode(topic.subject.tracking_mode)
    show_check = should_prompt_recall_check(context, days_since, tracking_mode=tracking_mode)

    return TopicRecallStatusResponse(
        topic_id=topic.id,
        topic_name=topic.name,
        subject_id=topic.subject_id,
        subject_context=context,
        subject_tracking_mode=tracking_mode,
        show_recall_check=show_check,
        days_since_last_touch=days_since,
        retrievability_pct=retrievability_pct,
        in_optimal_window=in_optimal,
        estimated_stability_days=topic.estimated_stability_days,
        review_count=topic.review_count,
    )


@router.post("/{topic_id}/merge", response_model=TopicResponse)
def merge_topics(
    topic_id: int,
    payload: TopicMergeRequest,
    db: Session = Depends(get_db),
) -> TopicResponse:
    """Fusiona source_topic_id dentro de topic_id en una sola transacción ACID."""
    if payload.source_topic_id == topic_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No se puede fusionar un tema consigo mismo.",
        )

    target = db.scalar(
        select(Topic).options(selectinload(Topic.subject)).where(Topic.id == topic_id)
    )
    source = db.get(Topic, payload.source_topic_id)

    if target is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe el tema destino con id={topic_id}.",
        )
    if source is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe el tema origen con id={payload.source_topic_id}.",
        )
    if source.subject_id != target.subject_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Solo se pueden fusionar temas pertenecientes a la misma materia.",
        )

    # 1. Reasignar sesiones del tema origen al tema destino
    db.execute(
        update(StudySession)
        .where(StudySession.topic_id == source.id)
        .values(topic_id=target.id)
    )

    # 2. Evitar ciclos al reasignar subtemas que apuntaban al tema origen
    if target.parent_topic_id == source.id:
        target.parent_topic_id = (
            source.parent_topic_id if source.parent_topic_id != target.id else None
        )
    db.execute(
        update(Topic)
        .where(Topic.parent_topic_id == source.id, Topic.id != target.id)
        .values(parent_topic_id=target.id)
    )

    # 3. Reasignar enlaces de transferencia evitando colisiones de PK compuesta
    existing_target_session_ids = set(
        db.scalars(
            select(SessionAppliedTopic.session_id).where(
                SessionAppliedTopic.topic_id == target.id
            )
        ).all()
    )
    if existing_target_session_ids:
        db.execute(
            delete(SessionAppliedTopic).where(
                SessionAppliedTopic.topic_id == source.id,
                SessionAppliedTopic.session_id.in_(existing_target_session_ids),
            )
        )
    db.execute(
        update(SessionAppliedTopic)
        .where(SessionAppliedTopic.topic_id == source.id)
        .values(topic_id=target.id)
    )

    # 4. Combinar alias (reasignando lista nueva para que SQLAlchemy detecte cambio JSONB)
    combined_aliases: list[str] = []
    for alias in [*(target.merged_aliases or []), source.name, *(source.merged_aliases or [])]:
        if alias and alias != target.name and alias not in combined_aliases:
            combined_aliases.append(alias)
    target.merged_aliases = combined_aliases

    # 5. Combinar métricas DSR y Maestría
    target.review_count = target.review_count + source.review_count
    target.mastery_xp = target.mastery_xp + source.mastery_xp
    target.estimated_stability_days = max(
        target.estimated_stability_days,
        source.estimated_stability_days,
    )
    if target.target_exam_date is None and source.target_exam_date is not None:
        target.target_exam_date = source.target_exam_date

    target_dt = _normalize_utc(target.last_reviewed_at)
    source_dt = _normalize_utc(source.last_reviewed_at)
    if target_dt is not None and source_dt is not None:
        target.last_reviewed_at = max(target_dt, source_dt)
    elif source_dt is not None:
        target.last_reviewed_at = source_dt

    target.mastery_tier = determine_mastery_tier(
        stability_days=target.estimated_stability_days,
        review_count=target.review_count,
        mastery_xp=target.mastery_xp,
    ).value

    # 6. Eliminar tema origen y confirmar transacción
    db.delete(source)
    db.commit()
    db.refresh(target)

    applied_count = (
        db.scalar(
            select(func.count(SessionAppliedTopic.session_id)).where(
                SessionAppliedTopic.topic_id == target.id
            )
        )
        or 0
    )
    return build_topic_response(target, applied_sessions_count=int(applied_count))
