"""Endpoints REST para gestión de Materias / Proyectos (/api/subjects)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import case, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.domain import ProgressLayer, SubjectContext, TrackingMode
from app.models import SessionAppliedTopic, StudySession, Subject, Topic
from app.routers.topics import build_topic_response
from app.schemas import SubjectCreate, SubjectResponse, SubjectSummaryResponse, SubjectUpdate
from app.time_utils import now_local

router = APIRouter(prefix="/api/subjects", tags=["Materias y Proyectos"])


@router.get("", response_model=list[SubjectSummaryResponse])
def list_subjects(
    tracking_mode: TrackingMode | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[SubjectSummaryResponse]:
    """Lista materias/proyectos con conteo de temas, sesiones, horas y Tasa Brain-First."""
    stmt = select(Subject).order_by(Subject.name.asc())
    if tracking_mode is not None:
        stmt = stmt.where(Subject.tracking_mode == tracking_mode.value)
    subjects = list(db.scalars(stmt).all())
    if not subjects:
        return []

    topic_counts = {
        subject_id: int(count)
        for subject_id, count in db.execute(
            select(Topic.subject_id, func.count(Topic.id)).group_by(Topic.subject_id)
        ).all()
    }

    session_stats_rows = db.execute(
        select(
            StudySession.subject_id,
            func.count(StudySession.id).label("session_count"),
            func.coalesce(func.sum(StudySession.duration_minutes), 0).label("total_minutes"),
            func.coalesce(
                func.sum(
                    case(
                        (
                            StudySession.progress_layer.in_(
                                [
                                    ProgressLayer.CONSOLIDADO_GENERATIVO.value,
                                    ProgressLayer.TRABAJO_PROFUNDO.value,
                                ]
                            ),
                            StudySession.duration_minutes,
                        ),
                        else_=0,
                    )
                ),
                0,
            ).label("consolidated_minutes"),
            func.coalesce(
                func.sum(
                    case(
                        (StudySession.ai_delegation_level.in_([0, 1]), 1),
                        else_=0,
                    )
                ),
                0,
            ).label("brain_first_count"),
        ).group_by(StudySession.subject_id)
    ).all()

    session_stats = {
        row.subject_id: (
            int(row.session_count),
            int(row.total_minutes),
            int(row.consolidated_minutes),
            int(row.brain_first_count),
        )
        for row in session_stats_rows
    }

    results: list[SubjectSummaryResponse] = []
    for subject in subjects:
        session_count, total_minutes, consolidated_minutes, brain_first_count = session_stats.get(
            subject.id,
            (0, 0, 0, 0),
        )
        brain_first_rate = (
            round((brain_first_count / session_count) * 100.0, 1) if session_count > 0 else None
        )
        results.append(
            SubjectSummaryResponse(
                id=subject.id,
                name=subject.name,
                context=SubjectContext(subject.context),
                tracking_mode=TrackingMode(subject.tracking_mode),
                color=subject.color,
                weekly_goal_hours=subject.weekly_goal_hours,
                created_at=subject.created_at,
                topic_count=topic_counts.get(subject.id, 0),
                session_count=session_count,
                total_hours=round(total_minutes / 60.0, 2),
                consolidated_hours=round(consolidated_minutes / 60.0, 2),
                brain_first_rate_pct=brain_first_rate,
            )
        )

    return results


@router.post("", response_model=SubjectResponse, status_code=status.HTTP_201_CREATED)
def create_subject(payload: SubjectCreate, db: Session = Depends(get_db)) -> SubjectResponse:
    """Crea una nueva materia o proyecto validando unicidad de nombre."""
    subject = Subject(
        name=payload.name,
        context=payload.context.value,
        tracking_mode=payload.tracking_mode.value,
        color=payload.color,
        weekly_goal_hours=payload.weekly_goal_hours,
    )
    db.add(subject)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe una materia o proyecto con el nombre '{payload.name}'.",
        ) from exc

    db.refresh(subject)
    return SubjectResponse(
        id=subject.id,
        name=subject.name,
        context=SubjectContext(subject.context),
        tracking_mode=TrackingMode(subject.tracking_mode),
        color=subject.color,
        weekly_goal_hours=subject.weekly_goal_hours,
        created_at=subject.created_at,
        topics=[],
    )


@router.get("/{subject_id}", response_model=SubjectResponse)
def get_subject(subject_id: int, db: Session = Depends(get_db)) -> SubjectResponse:
    """Obtiene una materia por ID junto con sus temas activos enriquecidos."""
    subject = db.scalar(
        select(Subject)
        .options(selectinload(Subject.topics).selectinload(Topic.subject))
        .where(Subject.id == subject_id)
    )
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la materia con id={subject_id}.",
        )

    topic_ids = [topic.id for topic in subject.topics]
    applied_counts: dict[int, int] = {}
    if topic_ids:
        rows = db.execute(
            select(SessionAppliedTopic.topic_id, func.count(SessionAppliedTopic.session_id))
            .where(SessionAppliedTopic.topic_id.in_(topic_ids))
            .group_by(SessionAppliedTopic.topic_id)
        ).all()
        applied_counts = {tid: int(cnt) for tid, cnt in rows}

    now_ref = now_local()
    sorted_topics = sorted(subject.topics, key=lambda t: t.name.lower())
    return SubjectResponse(
        id=subject.id,
        name=subject.name,
        context=SubjectContext(subject.context),
        tracking_mode=TrackingMode(subject.tracking_mode),
        color=subject.color,
        weekly_goal_hours=subject.weekly_goal_hours,
        created_at=subject.created_at,
        topics=[
            build_topic_response(
                topic,
                applied_sessions_count=applied_counts.get(topic.id, 0),
                reference_dt=now_ref,
            )
            for topic in sorted_topics
        ],
    )


@router.put("/{subject_id}", response_model=SubjectResponse)
def update_subject(
    subject_id: int,
    payload: SubjectUpdate,
    db: Session = Depends(get_db),
) -> SubjectResponse:
    """Actualiza nombre, contexto, color o meta semanal de una materia."""
    subject = db.scalar(
        select(Subject)
        .options(selectinload(Subject.topics).selectinload(Topic.subject))
        .where(Subject.id == subject_id)
    )
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la materia con id={subject_id}.",
        )

    if "name" in payload.model_fields_set and payload.name is not None:
        subject.name = payload.name
    if "context" in payload.model_fields_set and payload.context is not None:
        subject.context = payload.context.value
    if "tracking_mode" in payload.model_fields_set and payload.tracking_mode is not None:
        if payload.tracking_mode.value != subject.tracking_mode:
            existing_sessions = int(
                db.scalar(
                    select(func.count(StudySession.id)).where(
                        StudySession.subject_id == subject.id
                    )
                )
                or 0
            )
            if existing_sessions > 0:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=(
                        "No se puede cambiar el modo de seguimiento (Estudio/Trabajo) porque "
                        "este espacio ya tiene sesiones registradas."
                    ),
                )
        subject.tracking_mode = payload.tracking_mode.value
    if "color" in payload.model_fields_set and payload.color is not None:
        subject.color = payload.color
    if "weekly_goal_hours" in payload.model_fields_set and payload.weekly_goal_hours is not None:
        subject.weekly_goal_hours = payload.weekly_goal_hours

    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe una materia o proyecto con el nombre '{subject.name}'.",
        ) from exc

    db.refresh(subject)
    topic_ids = [topic.id for topic in subject.topics]
    applied_counts: dict[int, int] = {}
    if topic_ids:
        rows = db.execute(
            select(SessionAppliedTopic.topic_id, func.count(SessionAppliedTopic.session_id))
            .where(SessionAppliedTopic.topic_id.in_(topic_ids))
            .group_by(SessionAppliedTopic.topic_id)
        ).all()
        applied_counts = {tid: int(cnt) for tid, cnt in rows}

    now_ref = now_local()
    sorted_topics = sorted(subject.topics, key=lambda t: t.name.lower())
    return SubjectResponse(
        id=subject.id,
        name=subject.name,
        context=SubjectContext(subject.context),
        tracking_mode=TrackingMode(subject.tracking_mode),
        color=subject.color,
        weekly_goal_hours=subject.weekly_goal_hours,
        created_at=subject.created_at,
        topics=[
            build_topic_response(
                topic,
                applied_sessions_count=applied_counts.get(topic.id, 0),
                reference_dt=now_ref,
            )
            for topic in sorted_topics
        ],
    )


@router.delete("/{subject_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_subject(subject_id: int, db: Session = Depends(get_db)) -> Response:
    """Elimina una materia junto con sus temas y sesiones en cascada."""
    subject = db.get(Subject, subject_id)
    if subject is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la materia con id={subject_id}.",
        )

    db.delete(subject)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
