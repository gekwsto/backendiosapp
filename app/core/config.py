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

    # Generic (free) horoscope provider:
    #   "mock": deterministic local content, no external calls.
    #   "external": generic vendor-agnostic placeholder (adapt `_normalize`
    #       in external_provider.py to whichever vendor you plug in there).
    #   "freehoroscopeapi": live fetch from freehoroscopeapi.com (see
    #       FREE_HOROSCOPE_API_BASE_URL below) — used for real live daily
    #       horoscopes in development/production.
    GENERIC_HOROSCOPE_PROVIDER: Literal["mock", "external", "freehoroscopeapi"] = "mock"
    GENERIC_HOROSCOPE_API_KEY: str | None = None
    GENERIC_HOROSCOPE_API_URL: str | None = None

    # freehoroscopeapi.com — not a secret, just kept out of business logic
    # so the URL can change without touching provider code.
    FREE_HOROSCOPE_API_BASE_URL: str = "https://freehoroscopeapi.com"
    FREE_HOROSCOPE_API_CONNECT_TIMEOUT_SECONDS: float = 5.0
    FREE_HOROSCOPE_API_READ_TIMEOUT_SECONDS: float = 10.0

    # If every fallback (today's cache, live fetch, most recent older
    # cache) is exhausted, allow serving deterministic Mock content instead
    # of a hard error — DEV/STAGING ONLY, and only when explicitly opted
    # into here; never a silent default, and never allowed in production
    # regardless of this flag (see generic_horoscope_service.py).
    GENERIC_HOROSCOPE_DEV_MOCK_FALLBACK: bool = False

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
