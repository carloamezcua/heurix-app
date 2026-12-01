"""Punto de entrada FastAPI para StudyTracker."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

import app.models  # noqa: F401  # Registra modelos en Base.metadata antes de create_all
from app.config import APP_VERSION
from app.database import Base, engine, get_db
from app.routers import analytics, sessions, subjects, topics
from app.seed import seed_initial_data

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Crea las tablas relacionales y carga datos iniciales idempotentes al arrancar."""
    Base.metadata.create_all(bind=engine)
    seed_initial_data()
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

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend() -> FileResponse:
    """Sirve la interfaz principal del Espejo Analítico Visual."""
    return FileResponse(STATIC_DIR / "index.html")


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
