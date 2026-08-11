"""The FREE generic horoscope: 12 signs x 1 forecast/day, cached — never
recomputed per user, never called from the iOS app directly (see
GenericHoroscopeProvider's docstring).
"""

from datetime import date as date_, datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.enums import HoroscopePeriod, Language, ZodiacSign
from app.models.horoscope import DailyGenericHoroscope
from app.services.generic_horoscope.factory import get_generic_horoscope_provider
from app.services.timezone_utils import today_in_app_timezone


def get_or_create_daily_horoscope(
    db: Session,
    sign: ZodiacSign,
    language: Language = Language.el,
    period: HoroscopePeriod = HoroscopePeriod.daily,
    for_date: date_ | None = None,
) -> DailyGenericHoroscope:
    target_date = for_date or today_in_app_timezone()

    existing = (
        db.query(DailyGenericHoroscope)
        .filter_by(date=target_date, sign=sign, period=period, language=language)
        .one_or_none()
    )
    if existing is not None:
        return existing

    provider = get_generic_horoscope_provider()
    text = provider.get_horoscope(sign, period, language)

    record = DailyGenericHoroscope(
        date=target_date,
        sign=sign,
        period=period,
        language=language,
        title=text.title,
        summary=text.summary,
        prediction=text.prediction,
        source_provider=provider.name,
        generated_at=datetime.now(timezone.utc),
    )
    db.add(record)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        record = (
            db.query(DailyGenericHoroscope)
            .filter_by(date=target_date, sign=sign, period=period, language=language)
            .one()
        )
    return record


def generate_all_signs_for_date(
    db: Session, for_date: date_ | None = None, language: Language = Language.el
) -> list[DailyGenericHoroscope]:
    """Used by the nightly job — one pass, all 12 signs, idempotent."""
    return [
        get_or_create_daily_horoscope(db, sign, language=language, for_date=for_date)
        for sign in ZodiacSign
    ]
