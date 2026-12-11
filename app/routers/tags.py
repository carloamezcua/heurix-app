"""Endpoints REST para etiquetas transversales normalizadas (/api/tags)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.domain import normalize_tag_slug
from app.models import SessionTag, Tag
from app.schemas import TagCreate, TagSummaryResponse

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
