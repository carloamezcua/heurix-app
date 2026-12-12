"""Punto de entrada FastAPI para Heurix."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.config import APP_NAME, APP_VERSION
from app.database import get_db
from app.migrations import run_migrations
from app.routers import analytics, gamification, sessions, subjects, tags, topics
from app.seed import bootstrap_gamification, seed_initial_data
from app.services.exceptions import ServiceError

STATIC_DIR = Path(__file__).resolve().parent / "static"


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Ejecuta migraciones Alembic y carga datos iniciales idempotentes al arrancar."""
    run_migrations()
    seed_initial_data()
    bootstrap_gamification()
    yield


app = FastAPI(
    title=f"{APP_NAME} API",
    version=APP_VERSION,
    lifespan=lifespan,
)


@app.exception_handler(ServiceError)
async def handle_service_error(_request: Request, exc: ServiceError) -> JSONResponse:
    """Traduce excepciones de la capa de servicios a respuestas HTTP JSON estándar."""
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


@app.middleware("http")
async def disable_static_stale_cache(request: Request, call_next):
    """Fuerza revalidación de HTML/JS/CSS para evitar scripts viejos en navegadores embebidos."""
    response = await call_next(request)
    if request.url.path == "/" or request.url.path.startswith("/static/"):
        response.headers["Cache-Control"] = "no-cache"
    return response

app.include_router(subjects.router)
app.include_router(topics.router)
app.include_router(sessions.router)
app.include_router(tags.router)
app.include_router(analytics.router)
app.include_router(gamification.router)

app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/", include_in_schema=False)
def serve_frontend() -> FileResponse:
    """Sirve la interfaz principal del Espejo Analítico Visual."""
    return FileResponse(STATIC_DIR / "index.html")


@app.get("/favicon.ico", include_in_schema=False)
def serve_favicon() -> FileResponse:
    """Sirve el favicon oficial de Heurix para pestañas del navegador y /docs."""
    return FileResponse(STATIC_DIR / "img" / "heurix-favicon.png", media_type="image/png")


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
