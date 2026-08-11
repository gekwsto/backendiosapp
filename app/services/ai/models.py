"""What crosses the boundary between the astrology/scoring layer and the
AI content layer. An AIProvider receives only these — real, already
calculated numbers and aspect names — and returns only prose. It never
receives raw DB rows, and it never gets to invent a score, a sign, or an
aspect that isn't in here.
"""

from dataclasses import dataclass, field

from app.models.enums import ForecastCategory, Language, PersonalizationConfidence, ZodiacSign


@dataclass(frozen=True)
class DailyForecastContext:
    zodiac_sign: ZodiacSign
    date_iso: str
    scores: dict[ForecastCategory, int]
    key_transits: list[dict]  # AspectData.to_dict() shape: body_a/body_b/aspect/exact_angle/orb
    confidence: PersonalizationConfidence
    moon_sign: ZodiacSign | None = None
    ascendant_sign: ZodiacSign | None = None


@dataclass(frozen=True)
class DailyForecastText:
    summary: str
    advice: str
    category_texts: dict[ForecastCategory, str]


@dataclass(frozen=True)
class CompatibilityContext:
    user_sign: ZodiacSign
    partner_sign: ZodiacSign
    scores: dict[str, int]  # overall/love/emotional/communication/sexual_chemistry/long_term
    synastry_aspects: list[dict]
    confidence: PersonalizationConfidence
    user_ascendant: ZodiacSign | None = None
    partner_ascendant: ZodiacSign | None = None
    partner_label: str = "ο/η σύντροφος"


@dataclass(frozen=True)
class CompatibilityText:
    strengths: list[str]
    challenges: list[str]
    advice: str
    key_message: str
