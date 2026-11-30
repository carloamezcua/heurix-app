"""Punto de entrada FastAPI para StudyTracker."""

from __future__ import annotations

from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import APP_VERSION
from app.database import get_db

app = FastAPI(
    title="StudyTracker API",
    version=APP_VERSION,
)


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
