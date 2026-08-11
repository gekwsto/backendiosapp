from datetime import date, datetime, time, timezone
from zoneinfo import ZoneInfo

from app.core.config import get_settings


def get_app_timezone() -> ZoneInfo:
    """Never hardcode Europe/Athens elsewhere — read it from settings so a
    single environment variable controls every "what day is it" decision
    (job scheduling, `date.today()` for forecasts/horoscopes)."""
    return ZoneInfo(get_settings().APP_TIMEZONE)


def today_in_app_timezone() -> date:
    return datetime.now(get_app_timezone()).date()


def combine_birth_datetime_utc(
    birth_date: date,
    birth_time: time | None,
    tz_identifier: str | None,
) -> datetime:
    """Combines birth date + local wall-clock birth time into an absolute
    UTC instant, anchored to the birth place's IANA time zone — never the
    server's or the device's current time zone. When the birth time isn't
    known, falls back to local noon purely so *slow-moving* bodies (Sun,
    and usually Moon) still get a sensible sign; callers must still treat
    the result as `partial` confidence and must never compute an
    Ascendant/houses from it.
    """
    local_time = birth_time or time(12, 0)
    tz = ZoneInfo(tz_identifier) if tz_identifier else timezone.utc
    localized = datetime.combine(birth_date, local_time, tzinfo=tz)
    return localized.astimezone(timezone.utc)
