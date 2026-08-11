from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.enums import Language, ZodiacSign
from app.schemas.horoscope import HoroscopeOut
from app.services.generic_horoscope_service import GenericHoroscopeUnavailableError, get_or_create_daily_horoscope
from app.services.timezone_utils import today_in_app_timezone

router = APIRouter()


@router.get(
    "/horoscope/daily/{sign}",
    response_model=HoroscopeOut,
    summary="FREE generic daily horoscope for one zodiac sign",
)
def get_daily_horoscope(
    sign: ZodiacSign,
    language: Language = Query(default=None, description="Defaults to the app's configured default locale."),
    db: Session = Depends(get_db),
) -> HoroscopeOut:
    language = language or get_settings().DEFAULT_LOCALE
    target_date = today_in_app_timezone()
    try:
        record = get_or_create_daily_horoscope(db, sign=sign, language=language, for_date=target_date)
    except GenericHoroscopeUnavailableError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="The daily horoscope is temporarily unavailable. Please try again shortly.",
        ) from exc

    horoscope = HoroscopeOut.model_validate(record)
    if record.date != target_date:
        horoscope = horoscope.model_copy(update={"is_stale": True})
    return horoscope
