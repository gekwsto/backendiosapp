from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.models.enums import Language, ZodiacSign
from app.schemas.horoscope import HoroscopeOut
from app.services.generic_horoscope_service import get_or_create_daily_horoscope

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
    record = get_or_create_daily_horoscope(db, sign=sign, language=language)
    return HoroscopeOut.model_validate(record)
