"""Deterministic scoring engine: turns a list of real, calculated aspects
into 0-100 scores per forecast category. This is the one place that
decides "is this a good day for love/career/money/energy/mood" — the AI
layer (app.services.ai) only ever writes prose *about* a score it's
handed, it never invents or adjusts the number itself.

Configurable and unit-testable on purpose (see tests/test_scoring.py):
every constant that shapes a score lives in `ScoringConfig`, not scattered
through the function bodies.
"""

from dataclasses import dataclass, field

from app.models.enums import AspectType, CelestialBody, ForecastCategory
from app.services.astrology.models import AspectData

# How much a given aspect *type* helps (positive) or hurts (negative) a
# score, independent of which planets are involved. Conjunctions are mild
# and context-dependent (fusion of energies, not inherently good or bad),
# so they're weighted lightly rather than at full strength either way.
ASPECT_HARMONY: dict[AspectType, float] = {
    AspectType.trine: 1.0,
    AspectType.sextile: 0.6,
    AspectType.conjunction: 0.25,
    AspectType.square: -1.0,
    AspectType.opposition: -0.85,
}

# Which planets are considered "rulers" of each life area — a transit or
# natal placement counts toward a category's score only if it involves at
# least one of these bodies. Mirrors the astrological conventions the
# product spec calls out explicitly (Venus for love, Mars for drive, Mercury
# for communication, Jupiter/Saturn for opportunity/restriction, Moon for
# mood).
CATEGORY_RULERS: dict[ForecastCategory, set[CelestialBody]] = {
    ForecastCategory.love: {CelestialBody.venus, CelestialBody.moon, CelestialBody.mars},
    ForecastCategory.career: {CelestialBody.saturn, CelestialBody.jupiter, CelestialBody.mercury, CelestialBody.sun},
    ForecastCategory.money: {CelestialBody.jupiter, CelestialBody.venus, CelestialBody.saturn},
    ForecastCategory.energy: {CelestialBody.mars, CelestialBody.sun},
    ForecastCategory.mood: {CelestialBody.moon},
}


@dataclass(frozen=True)
class ScoringConfig:
    orb_limit_degrees: float = 3.0
    base_score: int = 50
    scale: float = 9.0
    min_score: int = 5
    max_score: int = 95


def _relevance(aspect: AspectData, rulers: set[CelestialBody]) -> int:
    """0, 1, or 2 — how many sides of this aspect touch the category's
    ruling planets. An aspect where *both* bodies are rulers (e.g.
    transiting Venus to natal Mars for `love`) counts double."""
    return (1 if aspect.body_a in rulers else 0) + (1 if aspect.body_b in rulers else 0)


def score_from_rulers(aspects: list[AspectData], rulers: set[CelestialBody], config: ScoringConfig = ScoringConfig()) -> int:
    """The general-purpose version of `score_category`: given any set of
    "ruling" bodies, turn the aspects that touch them into one 0-100 score.
    `score_category` (forecasts) and app.services.astrology.compatibility_scoring
    (synastry) both build on this rather than duplicating the math.
    """
    raw = 0.0
    for aspect in aspects:
        relevance = _relevance(aspect, rulers)
        if relevance == 0:
            continue
        harmony = ASPECT_HARMONY.get(aspect.aspect_type, 0.0)
        strength = max(0.0, 1.0 - (aspect.orb / config.orb_limit_degrees)) if config.orb_limit_degrees > 0 else 1.0
        raw += relevance * harmony * strength

    score = config.base_score + raw * config.scale
    return int(round(min(config.max_score, max(config.min_score, score))))


def score_category(aspects: list[AspectData], category: ForecastCategory, config: ScoringConfig = ScoringConfig()) -> int:
    return score_from_rulers(aspects, CATEGORY_RULERS[category], config)


def score_all_categories(
    aspects: list[AspectData], config: ScoringConfig = ScoringConfig()
) -> dict[ForecastCategory, int]:
    return {category: score_category(aspects, category, config) for category in ForecastCategory}


def most_significant_aspects(aspects: list[AspectData], limit: int = 6) -> list[AspectData]:
    """The aspects worth telling the AI layer / the user about — smallest
    orb (most exact) first, since those are astrologically the strongest."""
    return sorted(aspects, key=lambda a: a.orb)[:limit]
