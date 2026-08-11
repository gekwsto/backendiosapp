"""Production AstrologyProvider, backed by the Swiss Ephemeris
(`pyswisseph`).

LICENSING NOTE — read before an App Store release: Swiss Ephemeris is
dual-licensed (AGPL, or a commercial license from Astrodienst AG). Using it
inside a paid/closed-source iOS app almost certainly requires the
commercial license. This module isolates all Swiss-Ephemeris-specific code
behind the shared `AstrologyProvider` interface specifically so this can be
swapped for a differently-licensed ephemeris later without touching any
other layer — verify the licensing situation with Astrodienst before
shipping, and swap `ASTROLOGY_PROVIDER` if needed.

Only imported when `ASTROLOGY_PROVIDER=swisseph` — see
app.services.astrology.factory. Not importable at all on this project's
Windows dev machine without the pyswisseph wheel/build tools; runs fine in
the Linux Docker image (see requirements.txt).
"""

from datetime import datetime, timezone

from app.models.enums import CelestialBody
from app.services.astrology.models import ChartAngles, NatalChartData, PlanetPosition
from app.services.astrology.provider import AstrologyProvider

_HOUSE_SYSTEM_CODES = {
    "placidus": b"P",
    "whole_sign": b"W",
    "equal": b"E",
    "koch": b"K",
    "regiomontanus": b"R",
}


class SwissEphAstrologyProvider(AstrologyProvider):
    name = "swisseph"

    def __init__(self) -> None:
        try:
            import swisseph as swe
        except ImportError as exc:  # pragma: no cover - exercised only where pyswisseph is installed
            raise RuntimeError(
                "pyswisseph is not installed. It's a Linux-only dependency in requirements.txt "
                "(installs inside the Docker image). For local development without Docker, "
                "set ASTROLOGY_PROVIDER=mock instead."
            ) from exc

        self._swe = swe
        self._body_ids = {
            CelestialBody.sun: swe.SUN,
            CelestialBody.moon: swe.MOON,
            CelestialBody.mercury: swe.MERCURY,
            CelestialBody.venus: swe.VENUS,
            CelestialBody.mars: swe.MARS,
            CelestialBody.jupiter: swe.JUPITER,
            CelestialBody.saturn: swe.SATURN,
            CelestialBody.uranus: swe.URANUS,
            CelestialBody.neptune: swe.NEPTUNE,
            CelestialBody.pluto: swe.PLUTO,
        }

    def _julian_day_ut(self, moment_utc: datetime) -> float:
        if moment_utc.tzinfo is not None:
            moment_utc = moment_utc.astimezone(timezone.utc)
        hour_decimal = moment_utc.hour + moment_utc.minute / 60 + moment_utc.second / 3600
        return self._swe.julday(moment_utc.year, moment_utc.month, moment_utc.day, hour_decimal)

    def get_planetary_positions(self, moment_utc: datetime) -> list[PlanetPosition]:
        jd = self._julian_day_ut(moment_utc)
        positions = []
        for body, body_id in self._body_ids.items():
            xx, _flags = self._swe.calc_ut(jd, body_id)
            longitude = xx[0] % 360
            speed_in_longitude = xx[3]
            positions.append(
                PlanetPosition(body=body, longitude=longitude, is_retrograde=speed_in_longitude < 0)
            )
        return positions

    def calculate_natal_chart(
        self,
        birth_datetime_utc: datetime,
        latitude: float | None,
        longitude: float | None,
        house_system: str = "placidus",
    ) -> NatalChartData:
        planets = self.get_planetary_positions(birth_datetime_utc)

        if latitude is not None and longitude is not None:
            jd = self._julian_day_ut(birth_datetime_utc)
            house_code = _HOUSE_SYSTEM_CODES.get(house_system, b"P")
            cusps, ascmc = self._swe.houses(jd, latitude, longitude, house_code)
            ascendant = ascmc[0] % 360
            midheaven = ascmc[1] % 360
            angles = ChartAngles(ascendant_longitude=ascendant, midheaven_longitude=midheaven)
            # pyswisseph returns either a 12- or 13-element cusps tuple
            # depending on version (index 0 unused in the 13-element form).
            houses = [c % 360 for c in (cusps[1:13] if len(cusps) >= 13 else cusps[0:12])]
        else:
            angles = ChartAngles()
            houses = None
            house_system = "none"

        return NatalChartData(
            planets=planets,
            angles=angles,
            house_system=house_system,
            houses=houses,
            provider=self.name,
            is_mock_data=False,
        )
