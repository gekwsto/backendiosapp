"""The three nightly jobs described in the product spec:

    00:05 -> today's planetary positions (once, shared by everyone)
    00:10 -> the 12 generic (FREE) horoscopes, per configured language
    00:15+ -> personalized forecasts for every Premium user

Every job is idempotent (re-running it after a crash/restart just hits the
same unique-constrained rows and no-ops) and failures for one user/sign
never abort the batch for everyone else — see the try/except inside
`generate_premium_forecasts_job`.
"""

import logging

from app.db.session import SessionLocal
from app.models.enums import Language
from app.models.user import User
from app.services.daily_astrology_service import get_or_create_daily_positions
from app.services.generic_horoscope_service import fetch_all_daily_horoscopes
from app.services.personal_forecast_service import ProfileIncompleteError, get_or_generate_daily_forecast
from app.services.subscription_service import is_premium
from app.services.timezone_utils import today_in_app_timezone

logger = logging.getLogger(__name__)


def calculate_daily_positions_job() -> None:
    db = SessionLocal()
    try:
        record = get_or_create_daily_positions(db)
        logger.info("Daily planetary positions ready for %s (provider=%s)", record.date, record.provider)
    finally:
        db.close()


def generate_generic_horoscopes_job() -> None:
    """One sign failing (e.g. a freehoroscopeapi.com hiccup) never aborts
    the other 11 or the other configured languages — see
    fetch_all_daily_horoscopes for the per-sign retry/fallback behavior."""
    db = SessionLocal()
    try:
        target_date = today_in_app_timezone()
        for language in Language:
            result = fetch_all_daily_horoscopes(db, for_date=target_date, language=language)
            if result["failed"]:
                logger.error(
                    "Generic horoscopes for %s (%s): %d sign(s) permanently failed: %s",
                    target_date, language.value, len(result["failed"]), result["failed"],
                )
            logger.info(
                "Generic horoscopes ready for %s (%s): fetched=%d failed=%d already_cached=%d",
                target_date, language.value, len(result["succeeded"]), len(result["failed"]), len(result["already_cached"]),
            )
    finally:
        db.close()


def generate_premium_forecasts_job() -> None:
    """NOTE on scale: at 100k+ Premium users this per-user loop should
    become a queued/batched worker fan-out rather than one long-running
    cron invocation — the persistence model (idempotent, unique per
    user/date) already supports that without changes; only the job runner
    needs to change.
    """
    db = SessionLocal()
    generated, skipped, failed = 0, 0, 0
    try:
        for user in db.query(User).yield_per(200):
            if not is_premium(user) or user.birth_profile is None:
                skipped += 1
                continue
            try:
                get_or_generate_daily_forecast(db, user)
                generated += 1
            except ProfileIncompleteError:
                skipped += 1
            except Exception:  # noqa: BLE001 - one user's failure must not abort the batch
                failed += 1
                logger.exception("Failed to generate daily forecast for user_id=%s", user.id)
        logger.info("Premium forecast job done: generated=%s skipped=%s failed=%s", generated, skipped, failed)
    finally:
        db.close()
