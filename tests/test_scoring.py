from app.models.enums import AspectType, CelestialBody, ForecastCategory
from app.services.astrology.models import AspectData
from app.services.astrology.scoring import ScoringConfig, most_significant_aspects, score_all_categories, score_category


def _aspect(body_a, body_b, aspect_type, orb=0.0):
    exact_angle = {
        AspectType.conjunction: 0, AspectType.sextile: 60, AspectType.square: 90,
        AspectType.trine: 120, AspectType.opposition: 180,
    }[aspect_type]
    return AspectData(body_a=body_a, body_b=body_b, aspect_type=aspect_type, exact_angle=exact_angle, orb=orb)


def test_no_relevant_aspects_gives_neutral_score():
    # Mercury-Jupiter touches neither of love's rulers (venus/moon/mars).
    aspects = [_aspect(CelestialBody.mercury, CelestialBody.jupiter, AspectType.square)]
    config = ScoringConfig()
    assert score_category(aspects, ForecastCategory.love, config) == config.base_score


def test_harmonious_venus_aspect_raises_love_score():
    aspects = [_aspect(CelestialBody.venus, CelestialBody.moon, AspectType.trine, orb=0.0)]
    score = score_category(aspects, ForecastCategory.love)
    assert score > ScoringConfig().base_score


def test_hard_venus_aspect_lowers_love_score():
    aspects = [_aspect(CelestialBody.venus, CelestialBody.mars, AspectType.square, orb=0.0)]
    score = score_category(aspects, ForecastCategory.love)
    assert score < ScoringConfig().base_score


def test_wider_orb_has_less_effect_than_exact_aspect():
    exact = [_aspect(CelestialBody.venus, CelestialBody.moon, AspectType.trine, orb=0.0)]
    wide = [_aspect(CelestialBody.venus, CelestialBody.moon, AspectType.trine, orb=2.5)]
    config = ScoringConfig(orb_limit_degrees=3.0)
    assert score_category(exact, ForecastCategory.love, config) > score_category(wide, ForecastCategory.love, config)


def test_score_is_deterministic():
    aspects = [
        _aspect(CelestialBody.venus, CelestialBody.moon, AspectType.trine, orb=1.2),
        _aspect(CelestialBody.saturn, CelestialBody.sun, AspectType.square, orb=2.0),
    ]
    first = score_all_categories(aspects)
    second = score_all_categories(aspects)
    assert first == second


def test_scores_are_clamped_to_configured_bounds():
    config = ScoringConfig(min_score=5, max_score=95)
    many_harmonious = [_aspect(CelestialBody.venus, CelestialBody.moon, AspectType.trine, orb=0.0) for _ in range(50)]
    many_hard = [_aspect(CelestialBody.venus, CelestialBody.mars, AspectType.opposition, orb=0.0) for _ in range(50)]
    assert score_category(many_harmonious, ForecastCategory.love, config) == config.max_score
    assert score_category(many_hard, ForecastCategory.love, config) == config.min_score


def test_most_significant_aspects_orders_by_smallest_orb():
    aspects = [
        _aspect(CelestialBody.venus, CelestialBody.moon, AspectType.trine, orb=4.0),
        _aspect(CelestialBody.mars, CelestialBody.sun, AspectType.square, orb=0.5),
        _aspect(CelestialBody.jupiter, CelestialBody.saturn, AspectType.sextile, orb=2.0),
    ]
    ranked = most_significant_aspects(aspects, limit=2)
    assert [a.orb for a in ranked] == [0.5, 2.0]
