import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.jobs.scheduler import shutdown_scheduler, start_scheduler

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting %s in %s mode (astrology_provider=%s, ai_provider=%s)",
                settings.APP_NAME, settings.ENVIRONMENT, settings.ASTROLOGY_PROVIDER, settings.AI_PROVIDER)
    start_scheduler()
    yield
    shutdown_scheduler()


app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "Astrology backend for the AstroMe iOS app: natal charts, transits, "
        "generic + personalized daily forecasts, and compatibility/synastry. "
        "See README for the AstrologyProvider/AIProvider abstractions."
    ),
    version="0.1.0",
    lifespan=lifespan,
)

app.include_router(api_router, prefix="/api/v1")


@app.get("/health", tags=["health"], summary="Root-level liveness check")
def root_health() -> dict:
    return {"status": "ok"}
