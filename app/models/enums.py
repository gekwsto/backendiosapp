"""Shared vocabulary used across models, schemas and services.

Kept in one place so the astrology layer, the DB layer and the API layer
never drift apart on spelling of a sign/body/aspect name.
"""

from enum import Enum


class ZodiacSign(str, Enum):
    aries = "aries"
    taurus = "taurus"
    gemini = "gemini"
    cancer = "cancer"
    leo = "leo"
    virgo = "virgo"
    libra = "libra"
    scorpio = "scorpio"
    sagittarius = "sagittarius"
    capricorn = "capricorn"
    aquarius = "aquarius"
    pisces = "pisces"

    @classmethod
    def for_ecliptic_longitude(cls, degrees: float) -> "ZodiacSign":
        """Standard 30°-per-sign tropical zodiac, starting at Aries (0°)."""
        normalized = degrees % 360
        index = min(int(normalized // 30), 11)
        return list(cls)[index]


class CelestialBody(str, Enum):
    sun = "sun"
    moon = "moon"
    mercury = "mercury"
    venus = "venus"
    mars = "mars"
    jupiter = "jupiter"
    saturn = "saturn"
    uranus = "uranus"
    neptune = "neptune"
    pluto = "pluto"


class AngleBody(str, Enum):
    """Chart angles — calculated the same way as planets but not planets."""
    ascendant = "ascendant"
    midheaven = "midheaven"


class AspectType(str, Enum):
    conjunction = "conjunction"
    opposition = "opposition"
    trine = "trine"
    square = "square"
    sextile = "sextile"


# Exact angle (degrees) each aspect is centered on. Orbs are applied on top
# of these in app.services.astrology.aspects.
ASPECT_ANGLES: dict[AspectType, float] = {
    AspectType.conjunction: 0.0,
    AspectType.sextile: 60.0,
    AspectType.square: 90.0,
    AspectType.trine: 120.0,
    AspectType.opposition: 180.0,
}


class ForecastCategory(str, Enum):
    love = "love"
    career = "career"
    money = "money"
    energy = "energy"
    mood = "mood"


class PersonalizationConfidence(str, Enum):
    """How much of a personalized forecast/compatibility report is backed by
    a real birth time (houses, Ascendant) vs. Sun-sign-only data."""
    full = "full"       # exact birth time + place for everyone involved
    partial = "partial"  # birth date known, time unknown -> no houses/ascendant
    none = "none"        # not enough data to personalize at all


class HoroscopePeriod(str, Enum):
    daily = "daily"
    weekly = "weekly"
    monthly = "monthly"


class Language(str, Enum):
    el = "el"
    en = "en"


class SubscriptionStatus(str, Enum):
    active = "active"
    inactive = "inactive"
    cancelled = "cancelled"
    expired = "expired"
