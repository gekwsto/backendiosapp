"""Plain data carriers passed between astrology providers and the services
that consume them. Deliberately not SQLAlchemy models — these are what a
provider (Swiss Ephemeris today, something else tomorrow) hands back before
a service layer decides what to persist.
"""

from dataclasses import dataclass, field

from app.models.enums import AspectType, CelestialBody, ZodiacSign


@dataclass(frozen=True)
class PlanetPosition:
    body: CelestialBody
    longitude: float  # absolute ecliptic longitude, degrees, 0..<360
    is_retrograde: bool = False

    @property
    def sign(self) -> ZodiacSign:
        return ZodiacSign.for_ecliptic_longitude(self.longitude)

    @property
    def degree_in_sign(self) -> float:
        return self.longitude % 30

    def to_dict(self) -> dict:
        return {
            "body": self.body.value,
            "sign": self.sign.value,
            "longitude": round(self.longitude, 4),
            "degree_in_sign": round(self.degree_in_sign, 4),
            "is_retrograde": self.is_retrograde,
        }


@dataclass(frozen=True)
class ChartAngles:
    """Ascendant / Midheaven. Both `None` when no birth time+place is known."""
    ascendant_longitude: float | None = None
    midheaven_longitude: float | None = None

    @property
    def ascendant_sign(self) -> ZodiacSign | None:
        return ZodiacSign.for_ecliptic_longitude(self.ascendant_longitude) if self.ascendant_longitude is not None else None

    @property
    def midheaven_sign(self) -> ZodiacSign | None:
        return ZodiacSign.for_ecliptic_longitude(self.midheaven_longitude) if self.midheaven_longitude is not None else None


@dataclass(frozen=True)
class AspectData:
    body_a: CelestialBody
    body_b: CelestialBody
    aspect_type: AspectType
    exact_angle: float  # actual angular separation found, degrees
    orb: float          # how far from the aspect's perfect angle, degrees

    @property
    def strength(self) -> float:
        """0..1, 1.0 = exact. Linear falloff to 0 at the caller's configured
        orb limit is applied by the scoring layer, not here — this is just
        a convenience for cases (e.g. sorting) that want *some* notion of
        strength without knowing the orb limit that was used to find it."""
        return max(0.0, 1.0 - (self.orb / 10.0))

    def to_dict(self) -> dict:
        return {
            "body_a": self.body_a.value if hasattr(self.body_a, "value") else str(self.body_a),
            "body_b": self.body_b.value if hasattr(self.body_b, "value") else str(self.body_b),
            "aspect": self.aspect_type.value,
            "exact_angle": round(self.exact_angle, 2),
            "orb": round(self.orb, 2),
        }


@dataclass(frozen=True)
class NatalChartData:
    planets: list[PlanetPosition]
    angles: ChartAngles
    house_system: str
    houses: list[float] | None  # 12 house-cusp longitudes, or None if no birth time
    provider: str
    is_mock_data: bool

    def planet(self, body: CelestialBody) -> PlanetPosition | None:
        return next((p for p in self.planets if p.body == body), None)

    def house_of(self, longitude: float) -> int | None:
        """Which of the 12 houses a given ecliptic longitude falls in,
        given this chart's house cusps. `None` if houses weren't computed."""
        if not self.houses:
            return None
        for house_index in range(12):
            start = self.houses[house_index]
            end = self.houses[(house_index + 1) % 12]
            span = (end - start) % 360
            offset = (longitude - start) % 360
            if offset < span:
                return house_index + 1
        return 12
