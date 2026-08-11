"""Deterministic synastry scoring — the compatibility-report counterpart
to app.services.astrology.scoring. Builds on the same `score_from_rulers`
primitive so both pipelines share one scoring algorithm, just with
different rulership tables and a slightly gentler scale (synastry aspects
are inherently more numerous — two full charts cross-compared — so a
bigger scale would saturate every score at the extremes).
"""

from app.models.enums import CelestialBody
from app.services.astrology.models import AspectData
from app.services.astrology.scoring import ScoringConfig, score_from_rulers

COMPATIBILITY_RULERS: dict[str, set[CelestialBody]] = {
    "love": {CelestialBody.venus, CelestialBody.moon},
    "emotional": {CelestialBody.moon},
    "communication": {CelestialBody.mercury},
    "sexual_chemistry": {CelestialBody.venus, CelestialBody.mars},
    "long_term": {CelestialBody.saturn, CelestialBody.sun, CelestialBody.moon},
}

COMPATIBILITY_SCORING_CONFIG = ScoringConfig(orb_limit_degrees=6.0, base_score=50, scale=6.0, min_score=10, max_score=98)

# How much each dimension contributes to the overall score.
_OVERALL_WEIGHTS = {
    "love": 1.2,
    "emotional": 1.0,
    "communication": 0.8,
    "sexual_chemistry": 1.0,
    "long_term": 1.0,
}


def score_dimensions(aspects: list[AspectData], config: ScoringConfig = COMPATIBILITY_SCORING_CONFIG) -> dict[str, int]:
    return {
        dimension: score_from_rulers(aspects, rulers, config)
        for dimension, rulers in COMPATIBILITY_RULERS.items()
    }


def score_overall(dimension_scores: dict[str, int]) -> int:
    total_weight = sum(_OVERALL_WEIGHTS.values())
    weighted_sum = sum(dimension_scores[dim] * weight for dim, weight in _OVERALL_WEIGHTS.items())
    return int(round(weighted_sum / total_weight))


def score_all(aspects: list[AspectData], config: ScoringConfig = COMPATIBILITY_SCORING_CONFIG) -> dict[str, int]:
    dimensions = score_dimensions(aspects, config)
    return {**dimensions, "overall_score": score_overall(dimensions)}
