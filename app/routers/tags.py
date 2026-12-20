"""Endpoints REST para etiquetas transversales normalizadas (/api/tags)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.domain import normalize_tag_slug
from app.models import SessionTag, Tag
from app.schemas import TagCreate, TagSummaryResponse, TagUpdate, TagUpdateResponse

router = APIRouter(prefix="/api/tags", tags=["Etiquetas"])


@router.get("", response_model=list[TagSummaryResponse])
def list_tags(db: Session = Depends(get_db)) -> list[TagSummaryResponse]:
    """Lista etiquetas ordenadas por frecuencia de uso (autocompletado de baja fricción)."""
    rows = db.execute(
        select(
            Tag,
            func.count(SessionTag.session_id).label("session_count"),
        )
        .outerjoin(SessionTag, SessionTag.tag_id == Tag.id)
        .group_by(Tag.id)
        .order_by(func.count(SessionTag.session_id).desc(), Tag.name.asc())
    ).all()

    return [
        TagSummaryResponse(
            id=tag.id,
            name=tag.name,
            slug=tag.slug,
            color=tag.color,
            session_count=int(count),
        )
        for tag, count in rows
    ]


@router.post("", response_model=TagSummaryResponse, status_code=status.HTTP_201_CREATED)
def create_tag(payload: TagCreate, db: Session = Depends(get_db)) -> TagSummaryResponse:
    """Crea una etiqueta nueva validando unicidad por slug normalizado."""
    slug = normalize_tag_slug(payload.name)
    tag = Tag(name=slug, slug=slug, color=payload.color)
    db.add(tag)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Ya existe la etiqueta '#{slug}'.",
        ) from exc

    db.refresh(tag)
    return TagSummaryResponse(
        id=tag.id,
        name=tag.name,
        slug=tag.slug,
        color=tag.color,
        session_count=0,
    )


@router.put("/{tag_id}", response_model=TagUpdateResponse)
def update_tag(
    tag_id: int,
    payload: TagUpdate,
    db: Session = Depends(get_db),
) -> TagUpdateResponse:
    """Renombra, cambia color o fusiona una etiqueta en otra existente (ACID)."""
    tag = db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la etiqueta con id={tag_id}.",
        )

    target_slug = normalize_tag_slug(payload.name) if payload.name is not None else tag.slug
    existing = db.scalar(select(Tag).where(Tag.slug == target_slug, Tag.id != tag.id))

    if existing is not None:
        if not payload.merge_if_exists:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"Ya existe la etiqueta '#{target_slug}'. "
                    "Activa la fusión para combinar sus sesiones."
                ),
            )

        source_session_ids = set(
            db.scalars(select(SessionTag.session_id).where(SessionTag.tag_id == tag.id)).all()
        )
        target_session_ids = set(
            db.scalars(select(SessionTag.session_id).where(SessionTag.tag_id == existing.id)).all()
        )
        for sid in sorted(source_session_ids - target_session_ids):
            db.add(SessionTag(session_id=sid, tag_id=existing.id))

        if payload.color is not None:
            existing.color = payload.color

        db.delete(tag)
        db.commit()
        db.refresh(existing)
        final_count = int(
            db.scalar(
                select(func.count(SessionTag.session_id)).where(SessionTag.tag_id == existing.id)
            )
            or 0
        )
        return TagUpdateResponse(
            id=existing.id,
            name=existing.name,
            slug=existing.slug,
            color=existing.color,
            session_count=final_count,
            merged_into_existing=True,
        )

    tag.name = target_slug
    tag.slug = target_slug
    if payload.color is not None:
        tag.color = payload.color
    db.commit()
    db.refresh(tag)
    final_count = int(
        db.scalar(select(func.count(SessionTag.session_id)).where(SessionTag.tag_id == tag.id))
        or 0
    )
    return TagUpdateResponse(
        id=tag.id,
        name=tag.name,
        slug=tag.slug,
        color=tag.color,
        session_count=final_count,
        merged_into_existing=False,
    )


@router.delete("/{tag_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_tag(tag_id: int, db: Session = Depends(get_db)) -> Response:
    """Elimina una etiqueta y sus asociaciones en cascada sin tocar sesiones."""
    tag = db.get(Tag, tag_id)
    if tag is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe la etiqueta con id={tag_id}.",
        )
    db.delete(tag)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
