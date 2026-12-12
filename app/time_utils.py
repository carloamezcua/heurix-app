"""Utilidades centralizadas de reloj y zona horaria local para Heurix."""

from __future__ import annotations

from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

from app.config import get_settings


def get_app_timezone() -> ZoneInfo:
    """Devuelve la zona horaria IANA configurada en APP_TIMEZONE."""
    return ZoneInfo(get_settings().app_timezone)


def now_local(tz: ZoneInfo | None = None) -> datetime:
    """Devuelve la fecha y hora actual en la zona horaria local configurada."""
    return datetime.now(tz or get_app_timezone())


def today_local(tz: ZoneInfo | None = None) -> date:
    """Devuelve la fecha calendario actual en la zona horaria local configurada."""
    return now_local(tz).date()


def normalize_utc(dt: datetime | None) -> datetime | None:
    """Normaliza un datetime a UTC (trata valores naive como UTC por compatibilidad)."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def combine_session_datetime(
    session_date: date,
    start_time: time,
    tz: ZoneInfo | None = None,
) -> datetime:
    """Combina fecha y hora local de sesión y la convierte a UTC para TIMESTAMPTZ."""
    local_tz = tz or get_app_timezone()
    return datetime.combine(session_date, start_time, tzinfo=local_tz).astimezone(timezone.utc)


def to_local_date(dt: datetime, tz: ZoneInfo | None = None) -> date:
    """Convierte un datetime (naive o aware) a su fecha en la zona horaria local."""
    local_tz = tz or get_app_timezone()
    aware_utc = normalize_utc(dt)
    assert aware_utc is not None
    return aware_utc.astimezone(local_tz).date()
