"""Punto de entrada FastAPI para StudyTracker."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

import app.models  # noqa: F401  # Registra modelos en Base.metadata antes de create_all
from app.config import APP_VERSION
from app.database import Base, engine, get_db
from app.routers import analytics, sessions, subjects, topics


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Crea las tablas relacionales en PostgreSQL al iniciar la aplicación."""
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="StudyTracker API",
    version=APP_VERSION,
    lifespan=lifespan,
)

app.include_router(subjects.router)
app.include_router(topics.router)
app.include_router(sessions.router)
app.include_router(analytics.router)


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Verifica que la API esté activa y que PostgreSQL responda a SELECT 1."""
    try:
        db.execute(text("SELECT 1"))
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No se pudo conectar con PostgreSQL.",
        ) from exc

    return {
        "status": "ok",
        "database": "connected",
        "version": APP_VERSION,
    }
