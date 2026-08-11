from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.models.enums import Language


class Settings(BaseSettings):
    """Central app configuration, read from environment variables / .env.

    Nothing here is a secret default — anything sensitive (DB password, AI
    API key, JWT secret) must be supplied via the environment. See
    .env.example for the full list.
    """

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    APP_NAME: str = "AstroMe Backend"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "postgresql+psycopg://astrome:astrome@localhost:5432/astrome"

    # Timezone used for all "what day is it" / scheduled-job decisions.
    # Never hardcode Europe/Athens elsewhere — read it from here.
    APP_TIMEZONE: str = "Europe/Athens"

    # Astrology provider: "swisseph" (real ephemeris, production) or
    # "mock" (low-precision deterministic fallback, no native deps).
    ASTROLOGY_PROVIDER: Literal["swisseph", "mock"] = "mock"
    NATAL_ASPECT_ORB_DEGREES: float = 6.0
    TRANSIT_ASPECT_ORB_DEGREES: float = 3.0

    # Generic (free) horoscope provider: "mock" or "external".
    GENERIC_HOROSCOPE_PROVIDER: Literal["mock", "external"] = "mock"
    GENERIC_HOROSCOPE_API_KEY: str | None = None
    GENERIC_HOROSCOPE_API_URL: str | None = None

    # AI content-generation provider: "mock", "openai", or "anthropic".
    AI_PROVIDER: Literal["mock", "openai", "anthropic"] = "mock"
    AI_API_KEY: str | None = None
    AI_MODEL: str = "gpt-4o-mini"

    # Dev auth (no production identity provider wired up yet).
    AUTH_MODE: Literal["dev", "apple"] = "dev"
    DEV_AUTH_SECRET: str = "dev-only-insecure-secret-change-me"

    DEFAULT_LOCALE: Language = Language.el

    LOG_LEVEL: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings()
