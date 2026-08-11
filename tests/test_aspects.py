from app.models.enums import AspectType, CelestialBody
from app.services.astrology import aspects


def test_angular_separation_wraps_correctly():
    assert aspects.angular_separation(10, 20) == 10
    assert aspects.angular_separation(350, 10) == 20
    assert aspects.angular_separation(0, 180) == 180
    assert aspects.angular_separation(0, 359) == 1


def test_match_aspect_finds_exact_trine():
    match = aspects.match_aspect(0, 120, orb_degrees=6)
    assert match is not None
    aspect_type, exact_angle, orb = match
    assert aspect_type == AspectType.trine
    assert exact_angle == 120
    assert orb == 0


def test_match_aspect_respects_orb_limit():
    assert aspects.match_aspect(0, 130, orb_degrees=6) is None  # 10 degrees off trine, outside orb
    assert aspects.match_aspect(0, 124, orb_degrees=6) is not None  # 4 degrees off trine, inside orb


def test_match_aspect_picks_the_closest_aspect_when_several_are_in_range():
    # 92 degrees is 2 off a square (90) and 28 off a trine (120) — square wins.
    match = aspects.match_aspect(0, 92, orb_degrees=10)
    assert match[0] == AspectType.square
    assert match[2] == 2


def test_find_aspects_between_two_sets():
    set_a = [(CelestialBody.venus, 10.0)]
    # moon at 130 -> 120 degree separation from venus (trine, exact). sun at
    # 175 -> 165 degree separation, which is 15 degrees off the nearest
    # aspect (opposition, 180) — outside the orb, so no aspect is found.
    set_b = [(CelestialBody.moon, 130.0), (CelestialBody.sun, 175.0)]
    found = aspects.find_aspects_between(set_a, set_b, orb_degrees=6)
    assert len(found) == 1
    assert found[0].body_a == CelestialBody.venus
    assert found[0].body_b == CelestialBody.moon
    assert found[0].aspect_type == AspectType.trine


def test_find_aspects_within_does_not_duplicate_pairs():
    positions = [(CelestialBody.sun, 0.0), (CelestialBody.moon, 120.0), (CelestialBody.venus, 240.0)]
    found = aspects.find_aspects_within(positions, orb_degrees=6)
    # sun-moon (120, trine), sun-venus (240 -> 120 separation, trine), moon-venus (120, trine) = 3 pairs
    assert len(found) == 3
    pairs = {frozenset((a.body_a, a.body_b)) for a in found}
    assert frozenset((CelestialBody.sun, CelestialBody.moon)) in pairs
    assert frozenset((CelestialBody.sun, CelestialBody.venus)) in pairs
    assert frozenset((CelestialBody.moon, CelestialBody.venus)) in pairs
