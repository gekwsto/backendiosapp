import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.core.config import get_settings
from app.jobs.daily_jobs import (
    calculate_daily_positions_job,
    generate_generic_horoscopes_job,
    generate_premium_forecasts_job,
)
from app.services.timezone_utils import get_app_timezone

logger = logging.getLogger(__name__)

_scheduler: BackgroundScheduler | None = None


def start_scheduler() -> BackgroundScheduler:
    global _scheduler
    if _scheduler is not None:
        return _scheduler

    settings = get_settings()
    tz = get_app_timezone()
    scheduler = BackgroundScheduler(timezone=tz)

    scheduler.add_job(
        calculate_daily_positions_job, CronTrigger(hour=0, minute=5, timezone=tz),
        id="calculate_daily_positions", replace_existing=True, misfire_grace_time=3600,
    )
    scheduler.add_job(
        generate_generic_horoscopes_job, CronTrigger(hour=0, minute=10, timezone=tz),
        id="generate_generic_horoscopes", replace_existing=True, misfire_grace_time=3600,
    )
    scheduler.add_job(
        generate_premium_forecasts_job, CronTrigger(hour=0, minute=15, timezone=tz),
        id="generate_premium_forecasts", replace_existing=True, misfire_grace_time=3600,
    )

    scheduler.start()
    logger.info("Scheduler started (timezone=%s)", settings.APP_TIMEZONE)
    _scheduler = scheduler
    return scheduler


def shutdown_scheduler() -> None:
    global _scheduler
    if _scheduler is not None:
        _scheduler.shutdown(wait=False)
        _scheduler = None
