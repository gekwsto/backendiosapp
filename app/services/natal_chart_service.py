"""Builds/recalculates a user's natal chart.

    BirthProfile
         v
    AstrologyProvider.calculate_natal_chart()
         v
    NatalChart + NatalPlanet[] + NatalAspect[] (persisted)
         v
    BirthProfile.moon_sign / ascendant_sign refreshed (denormalized cache)

Called once when birth details are first saved, and again any time they
change (see app.api.v1.endpoints.profile) — never recalculated on every
read.
"""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.birth_profile import BirthProfile
from app.models.enums import CelestialBody, PersonalizationConfidence
from app.models.natal_chart import NatalAspect, NatalChart, NatalPlanet
from app.models.user import User
from app.services.astrology.factory import get_astrology_provider
from app.services.timezone_utils import combine_birth_datetime_utc


def recalculate_natal_chart(db: Session, user: User) -> NatalChart:
    profile = user.birth_profile
    if profile is None:
        raise ValueError("User has no birth profile yet — cannot calculate a natal chart.")

    settings = get_settings()
    provider = get_astrology_provider()

    has_precise_time = profile.has_precise_birth_time
    birth_datetime_utc = combine_birth_datetime_utc(profile.birth_date, profile.birth_time, profile.timezone)

    chart_data = provider.calculate_natal_chart(
        birth_datetime_utc=birth_datetime_utc,
        latitude=profile.latitude if has_precise_time else None,
        longitude=profile.longitude if has_precise_time else None,
    )
    confidence = PersonalizationConfidence.full if has_precise_time else PersonalizationConfidence.partial

    natal_chart = db.query(NatalChart).filter_by(user_id=user.id).one_or_none()
    if natal_chart is None:
        natal_chart = NatalChart(user_id=user.id)
        db.add(natal_chart)

    natal_chart.house_system = chart_data.house_system
    natal_chart.ascendant_sign = chart_data.angles.ascendant_sign
    natal_chart.ascendant_degree = (
        chart_data.angles.ascendant_longitude % 30 if chart_data.angles.ascendant_longitude is not None else None
    )
    natal_chart.midheaven_sign = chart_data.angles.midheaven_sign
    natal_chart.midheaven_degree = (
        chart_data.angles.midheaven_longitude % 30 if chart_data.angles.midheaven_longitude is not None else None
    )
    natal_chart.personalization_confidence = confidence
    natal_chart.provider = provider.name
    natal_chart.is_mock_data = chart_data.is_mock_data
    natal_chart.calculated_at = datetime.now(timezone.utc)
    db.flush()

    # Flush the clear()s immediately, each on their own: SQLAlchemy's
    # default flush ordering issues INSERTs before DELETEs, so replacing a
    # collection in one flush (clear + re-append, sharing the same unique
    # (natal_chart_id, body) key) would insert the new rows while the old
    # ones the unique constraint conflicts with are still there.
    natal_chart.planets.clear()
    db.flush()
    for planet in chart_data.planets:
        natal_chart.planets.append(
            NatalPlanet(
                body=planet.body,
                sign=planet.sign,
                degree_in_sign=planet.degree_in_sign,
                longitude=planet.longitude,
                house=chart_data.house_of(planet.longitude),
                is_retrograde=planet.is_retrograde,
            )
        )

    natal_chart.aspects.clear()
    db.flush()
    for aspect in provider.calculate_natal_aspects(chart_data, orb_degrees=settings.NATAL_ASPECT_ORB_DEGREES):
        natal_chart.aspects.append(
            NatalAspect(
                body_a=aspect.body_a,
                body_b=aspect.body_b,
                aspect_type=aspect.aspect_type,
                exact_angle=aspect.exact_angle,
                orb=aspect.orb,
            )
        )

    moon_placement = chart_data.planet(CelestialBody.moon)
    profile.moon_sign = moon_placement.sign if moon_placement else None
    profile.ascendant_sign = chart_data.angles.ascendant_sign

    db.commit()
    db.refresh(natal_chart)
    return natal_chart


def ensure_natal_chart(db: Session, user: User) -> NatalChart:
    """Returns the user's natal chart, calculating it for the first time if
    it doesn't exist yet (e.g. a user whose profile was saved before this
    endpoint existed)."""
    if user.natal_chart is not None:
        return user.natal_chart
    return recalculate_natal_chart(db, user)
