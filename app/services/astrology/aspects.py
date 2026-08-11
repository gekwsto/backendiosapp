"""Pure geometry: turning two sets of ecliptic longitudes into aspects.

Deliberately provider-agnostic — Swiss Ephemeris and the mock provider both
hand this module plain (body, longitude) pairs, so aspect-finding logic is
written and tested exactly once regardless of which provider produced the
positions.
"""

from itertools import combinations

from app.models.enums import ASPECT_ANGLES, AspectType
from app.services.astrology.models import AspectData


def angular_separation(longitude_a: float, longitude_b: float) -> float:
    """Shortest angular distance between two ecliptic longitudes, 0..180."""
    diff = abs(longitude_a - longitude_b) % 360
    return diff if diff <= 180 else 360 - diff


def match_aspect(longitude_a: float, longitude_b: float, orb_degrees: float) -> tuple[AspectType, float, float] | None:
    """The best-fitting aspect between two longitudes within `orb_degrees`,
    or None. Returns (aspect_type, exact_angular_separation, orb)."""
    separation = angular_separation(longitude_a, longitude_b)
    best: tuple[AspectType, float, float] | None = None
    for aspect_type, target_angle in ASPECT_ANGLES.items():
        orb = abs(separation - target_angle)
        if orb <= orb_degrees and (best is None or orb < best[2]):
            best = (aspect_type, separation, orb)
    return best


def find_aspects_between(
    positions_a: list[tuple],
    positions_b: list[tuple],
    orb_degrees: float,
) -> list[AspectData]:
    """Every aspect between one set of (body, longitude) pairs and another
    — e.g. today's transits vs. a natal chart, or user's natal chart vs.
    partner's natal chart. Same-body pairs are included on purpose (a
    transiting planet can legitimately aspect its own natal position).
    """
    results = []
    for body_a, longitude_a in positions_a:
        for body_b, longitude_b in positions_b:
            match = match_aspect(longitude_a, longitude_b, orb_degrees)
            if match:
                aspect_type, exact_angle, orb = match
                results.append(
                    AspectData(body_a=body_a, body_b=body_b, aspect_type=aspect_type, exact_angle=exact_angle, orb=orb)
                )
    return results


def find_aspects_within(positions: list[tuple], orb_degrees: float) -> list[AspectData]:
    """Every aspect among bodies in the *same* chart (e.g. natal Venus vs.
    natal Moon). Each unordered pair is considered once.
    """
    results = []
    for (body_a, longitude_a), (body_b, longitude_b) in combinations(positions, 2):
        match = match_aspect(longitude_a, longitude_b, orb_degrees)
        if match:
            aspect_type, exact_angle, orb = match
            results.append(
                AspectData(body_a=body_a, body_b=body_b, aspect_type=aspect_type, exact_angle=exact_angle, orb=orb)
            )
    return results
