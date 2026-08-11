"""The Premium personalized daily forecast pipeline — the heart of the
vertical slice:

    natal chart (persisted) + today's planetary positions (persisted, shared)
                            v
                  AstrologyProvider.calculate_transits()
                            v
                  natal <-> transit aspects (real, calculated)
                            v
              app.services.astrology.scoring (deterministic 0-100 scores)
                            v
                  AIProvider.generate_daily_forecast() (writes prose ABOUT the scores)
                            v
                  DailyPersonalForecast + ForecastScore[] (persisted, unique per user/date/language)

Generated once per (user, date, language) and reused for every subsequent
read of that day — see get_or_generate_daily_forecast.
"""

from datetime import date as date_, datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.enums import Language, PersonalizationConfidence
from app.models.forecast import DailyPersonalForecast, ForecastScore
from app.models.user import User
from app.services.ai.factory import get_ai_provider
from app.services.ai.models import DailyForecastContext
from app.services.astrology.factory import get_astrology_provider
from app.services.astrology.models import ChartAngles, NatalChartData, PlanetPosition
from app.services.astrology.scoring import most_significant_aspects, score_all_categories
from app.services.daily_astrology_service import get_or_create_daily_positions, positions_from_record
from app.services.deterministic import pick_from, pick_int
from app.services.natal_chart_service import ensure_natal_chart
from app.services.timezone_utils import today_in_app_timezone

_LUCKY_COLORS = {
    Language.el: ["μπλε", "χρυσό", "πράσινο", "μοβ", "κόκκινο", "ασημί", "τιρκουάζ", "κίτρινο"],
    Language.en: ["blue", "gold", "green", "purple", "red", "silver", "turquoise", "yellow"],
}


class ProfileIncompleteError(Exception):
    """Raised when a user without a saved birth profile asks for a
    personalized forecast — the API layer turns this into a 422."""


def get_or_generate_daily_forecast(
    db: Session, user: User, target_date: date_ | None = None, language: Language | None = None
) -> DailyPersonalForecast:
    target_date = target_date or today_in_app_timezone()
    language = language or user.locale

    existing = (
        db.query(DailyPersonalForecast)
        .filter_by(user_id=user.id, date=target_date, language=language)
        .one_or_none()
    )
    if existing is not None:
        return existing

    return _generate(db, user, target_date, language)


def _generate(db: Session, user: User, target_date: date_, language: Language) -> DailyPersonalForecast:
    profile = user.birth_profile
    if profile is None:
        raise ProfileIncompleteError("Save a birth profile before requesting a personal forecast.")

    settings = get_settings()
    natal_chart = ensure_natal_chart(db, user)
    daily_positions = get_or_create_daily_positions(db, for_date=target_date)
    transiting_positions = positions_from_record(daily_positions)

    natal_chart_data = NatalChartData(
        planets=[
            PlanetPosition(body=p.body, longitude=p.longitude, is_retrograde=p.is_retrograde)
            for p in natal_chart.planets
        ],
        angles=ChartAngles(),
        house_system=natal_chart.house_system,
        houses=None,
        provider=natal_chart.provider,
        is_mock_data=natal_chart.is_mock_data,
    )

    provider = get_astrology_provider()
    transit_aspects = provider.calculate_transits(
        natal_chart_data, transiting_positions, orb_degrees=settings.TRANSIT_ASPECT_ORB_DEGREES
    )
    scores = score_all_categories(transit_aspects)
    key_transits = [a.to_dict() for a in most_significant_aspects(transit_aspects, limit=6)]

    context = DailyForecastContext(
        zodiac_sign=profile.zodiac_sign,
        date_iso=target_date.isoformat(),
        scores=scores,
        key_transits=key_transits,
        confidence=natal_chart.personalization_confidence,
        moon_sign=profile.moon_sign,
        ascendant_sign=profile.ascendant_sign,
    )
    ai_provider = get_ai_provider()
    text = ai_provider.generate_daily_forecast(context, language)

    seed = f"{user.id}|{target_date.isoformat()}"
    lucky_number = pick_int(f"{seed}|lucky_number", 1, 99)
    lucky_color = pick_from(f"{seed}|lucky_color", _LUCKY_COLORS[language])

    forecast = DailyPersonalForecast(
        user_id=user.id,
        date=target_date,
        language=language,
        summary=text.summary,
        advice=text.advice,
        lucky_number=lucky_number,
        lucky_color=lucky_color,
        key_transits=key_transits,
        personalization_confidence=natal_chart.personalization_confidence,
        ai_provider=ai_provider.name,
        generated_at=datetime.now(timezone.utc),
    )
    for category, score in scores.items():
        forecast.scores.append(ForecastScore(category=category, score=score, text=text.category_texts[category]))

    db.add(forecast)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        forecast = (
            db.query(DailyPersonalForecast)
            .filter_by(user_id=user.id, date=target_date, language=language)
            .one()
        )
    else:
        db.refresh(forecast)
    return forecast
