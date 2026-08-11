from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.enums import Language
from app.models.user import User
from app.schemas.forecast import DailyForecastOut
from app.services.personal_forecast_service import ProfileIncompleteError, get_or_generate_daily_forecast
from app.services.subscription_service import is_premium

router = APIRouter()


def _require_premium(user: User) -> None:
    if not is_premium(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This feature requires an active Premium subscription.",
        )


@router.get(
    "/me/daily-forecast",
    response_model=DailyForecastOut,
    summary="Today's personalized forecast (Premium) — generated on first request of the day",
)
def get_my_daily_forecast(
    language: Language | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyForecastOut:
    _require_premium(user)
    try:
        forecast = get_or_generate_daily_forecast(db, user, language=language)
    except ProfileIncompleteError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return DailyForecastOut.from_model(forecast)


@router.post(
    "/me/daily-forecast/generate",
    response_model=DailyForecastOut,
    summary="Force (re-)generation of today's personalized forecast",
)
def generate_my_daily_forecast(
    language: Language | None = Query(default=None),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> DailyForecastOut:
    _require_premium(user)
    try:
        forecast = get_or_generate_daily_forecast(db, user, language=language)
    except ProfileIncompleteError as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=str(exc)) from exc
    return DailyForecastOut.from_model(forecast)
