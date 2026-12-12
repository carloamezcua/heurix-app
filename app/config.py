from functools import lru_cache
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

APP_NAME = "Heurix"
APP_VERSION = "1.1.1"


class Settings(BaseSettings):
    """Configuración de entorno para Heurix."""

    database_url: str = "postgresql+psycopg://studytracker:cambia_esta_clave_local@db:5432/studytracker_db"
    auto_seed: bool = True
    app_timezone: str = "America/Mexico_City"

    @field_validator("app_timezone")
    @classmethod
    def validate_app_timezone(cls, value: str) -> str:
        cleaned = value.strip()
        try:
            ZoneInfo(cleaned)
        except ZoneInfoNotFoundError as exc:
            raise ValueError(f"Zona horaria IANA inválida en APP_TIMEZONE: '{value}'.") from exc
        return cleaned

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


@lru_cache
def get_settings() -> Settings:
    """Devuelve la instancia cacheada de configuración."""
    return Settings()
