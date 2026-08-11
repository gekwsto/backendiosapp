"""The FREE generic horoscope: 12 signs x 1 forecast/day, cached — never
recomputed per user, never called from the iOS app directly (see
GenericHoroscopeProvider's docstring).

Fallback chain when a live provider (e.g. FreeHoroscopeAPIProvider) fails,
in priority order:
  1. Today's cached row (checked before any external call is even made).
  2. A fresh live fetch from the active provider.
  3. The most recent *older* cached row for the same sign/period/language,
     served as-is (its own true `date`, never relabeled as today) — the
     API route flags this `is_stale=True` rather than presenting it as
     current.
  4. DEV/STAGING ONLY, and only when GENERIC_HOROSCOPE_DEV_MOCK_FALLBACK is
     explicitly set: deterministic Mock content, tagged
     source_provider="mock-fallback" so it's visible in the DB that this
     wasn't real provider content.
  5. `GenericHoroscopeUnavailableError` — the route turns this into a
     controlled 503, never a bare 500.
"""

import concurrent.futures
import logging
from datetime import date as date_, datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.enums import HoroscopePeriod, Language, ZodiacSign
from app.models.horoscope import DailyGenericHoroscope
from app.services.generic_horoscope.factory import get_generic_horoscope_provider
from app.services.generic_horoscope.provider import GenericHoroscopeProvider, GenericHoroscopeText
from app.services.timezone_utils import today_in_app_timezone

logger = logging.getLogger(__name__)


class GenericHoroscopeUnavailableError(Exception):
    """Every fallback in the chain above has been exhausted."""


def _existing(
    db: Session, sign: ZodiacSign, period: HoroscopePeriod, language: Language, target_date: date_
) -> DailyGenericHoroscope | None:
    return (
        db.query(DailyGenericHoroscope)
        .filter_by(date=target_date, sign=sign, period=period, language=language)
        .one_or_none()
    )


def _latest_older(
    db: Session, sign: ZodiacSign, period: HoroscopePeriod, language: Language, before_date: date_
) -> DailyGenericHoroscope | None:
    return (
        db.query(DailyGenericHoroscope)
        .filter(
            DailyGenericHoroscope.sign == sign,
            DailyGenericHoroscope.period == period,
            DailyGenericHoroscope.language == language,
            DailyGenericHoroscope.date < before_date,
        )
        .order_by(DailyGenericHoroscope.date.desc())
        .first()
    )


def _save(
    db: Session,
    sign: ZodiacSign,
    period: HoroscopePeriod,
    language: Language,
    target_date: date_,
    text: GenericHoroscopeText,
    source_provider: str,
) -> DailyGenericHoroscope:
    record = DailyGenericHoroscope(
        date=target_date,
        sign=sign,
        period=period,
        language=language,
        title=text.title,
        summary=text.summary,
        prediction=text.prediction,
        source_provider=source_provider,
        generated_at=datetime.now(timezone.utc),
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError:
        # Unique constraint on (date, sign, period, language) — another
        # request/job run won the race and already inserted this slot.
        db.rollback()
        existing = _existing(db, sign, period, language, target_date)
        if existing is None:
            raise  # genuinely unexpected; don't silently swallow it
        record = existing
    return record


def _dev_mock_fallback_allowed() -> bool:
    settings = get_settings()
    # Never in production, regardless of the flag — belt and suspenders on
    # top of the flag itself defaulting to False.
    return settings.ENVIRONMENT != "production" and settings.GENERIC_HOROSCOPE_DEV_MOCK_FALLBACK


def get_or_create_daily_horoscope(
    db: Session,
    sign: ZodiacSign,
    language: Language = Language.el,
    period: HoroscopePeriod = HoroscopePeriod.daily,
    for_date: date_ | None = None,
    provider: GenericHoroscopeProvider | None = None,
) -> DailyGenericHoroscope:
    """Lazy-population entry point behind `GET /horoscope/daily/{sign}`:
    return today's cached row if present; otherwise fetch-and-cache it —
    so the first user of the day gets it even if the nightly job hasn't
    run (or already ran and every sign is a plain cache hit for everyone
    after that).
    """
    target_date = for_date or today_in_app_timezone()

    existing = _existing(db, sign, period, language, target_date)
    if existing is not None:
        logger.info("CACHE HIT -> generic horoscope sign=%s date=%s (no external call)", sign.value, target_date)
        return existing

    active_provider = provider or get_generic_horoscope_provider()

    try:
        text = active_provider.get_horoscope(sign, period, language)
    except Exception:  # noqa: BLE001 - provider failure must fall back, not crash the request
        logger.exception("Generic horoscope provider %r failed for sign=%s", active_provider.name, sign.value)

        stale = _latest_older(db, sign, period, language, target_date)
        if stale is not None:
            logger.warning(
                "Serving stale generic horoscope (date=%s, requested=%s) for sign=%s after provider failure",
                stale.date, target_date, sign.value,
            )
            return stale

        if _dev_mock_fallback_allowed():
            from app.services.generic_horoscope.mock_provider import MockGenericHoroscopeProvider

            logger.warning("Falling back to Mock generic horoscope content for sign=%s (dev-only)", sign.value)
            mock_text = MockGenericHoroscopeProvider().get_horoscope(sign, period, language)
            return _save(db, sign, period, language, target_date, mock_text, source_provider="mock-fallback")

        raise GenericHoroscopeUnavailableError(
            f"No horoscope available for sign={sign.value} date={target_date}: "
            f"live fetch failed and no cached fallback exists."
        ) from None

    return _save(db, sign, period, language, target_date, text, source_provider=active_provider.name)


def fetch_all_daily_horoscopes(
    db: Session,
    for_date: date_ | None = None,
    language: Language = Language.el,
    period: HoroscopePeriod = HoroscopePeriod.daily,
    provider: GenericHoroscopeProvider | None = None,
    max_workers: int = 4,
) -> dict[str, list[str]]:
    """Batch entry point for the nightly job: ensures all 12 signs have a
    cached row for `for_date`. Idempotent (signs that already have a row
    are skipped with zero external calls). Fetches the remaining signs
    concurrently — bounded (`max_workers`, default 4): only 12 signs
    total, no reason to either hammer the upstream API with 12 at once or
    fetch them one at a time — then writes to the DB sequentially in the
    calling thread, since a single SQLAlchemy `Session` is not safe to use
    from multiple threads at once.

    A sign that fails is retried once (a second, smaller concurrent pass
    over just the failures) before being given up on; one sign failing
    permanently never prevents the other 11 from being saved.

    Returns `{"succeeded": [...], "failed": [...], "already_cached": [...]}`
    (zodiac sign values) for the caller to log/alert on.
    """
    target_date = for_date or today_in_app_timezone()
    active_provider = provider or get_generic_horoscope_provider()

    already_cached = [
        sign for sign in ZodiacSign if _existing(db, sign, period, language, target_date) is not None
    ]
    missing = [sign for sign in ZodiacSign if sign not in already_cached]

    succeeded: list[ZodiacSign] = []

    def _fetch_one(sign: ZodiacSign) -> tuple[ZodiacSign, GenericHoroscopeText | None]:
        try:
            return sign, active_provider.get_horoscope(sign, period, language)
        except Exception:  # noqa: BLE001 - one sign's failure must not abort the batch
            logger.exception("Batch fetch failed for sign=%s (provider=%r)", sign.value, active_provider.name)
            return sign, None

    def _run_pass(signs: list[ZodiacSign]) -> list[ZodiacSign]:
        if not signs:
            return []
        still_failed: list[ZodiacSign] = []
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(max_workers, len(signs))) as pool:
            for sign, text in pool.map(_fetch_one, signs):
                if text is None:
                    still_failed.append(sign)
                else:
                    _save(db, sign, period, language, target_date, text, source_provider=active_provider.name)
                    succeeded.append(sign)
        return still_failed

    first_pass_failed = _run_pass(missing)
    failed = first_pass_failed
    if first_pass_failed:
        logger.warning(
            "Retrying %d failed sign(s) for %s/%s: %s",
            len(first_pass_failed), target_date, language.value, [s.value for s in first_pass_failed],
        )
        failed = _run_pass(first_pass_failed)
        if failed:
            logger.error(
                "Generic horoscope batch fetch permanently failed for %s/%s: %s",
                target_date, language.value, [s.value for s in failed],
            )

    return {
        "succeeded": [s.value for s in succeeded],
        "failed": [s.value for s in failed],
        "already_cached": [s.value for s in already_cached],
    }


def generate_all_signs_for_date(
    db: Session, for_date: date_ | None = None, language: Language = Language.el
) -> list[DailyGenericHoroscope]:
    """Kept for existing callers expecting the full list of records back
    (same signature/return type as before). Delegates to
    `fetch_all_daily_horoscopes` for the actual (now failure-resilient)
    work — see that function's docstring for the fallback/retry behavior."""
    fetch_all_daily_horoscopes(db, for_date=for_date, language=language)
    target_date = for_date or today_in_app_timezone()
    return db.query(DailyGenericHoroscope).filter_by(date=target_date, language=language).all()
