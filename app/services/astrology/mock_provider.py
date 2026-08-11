"""Development/fallback AstrologyProvider — no native dependencies.

IMPORTANT — precision and intended use:

This provider computes planetary positions from classic low-precision
Keplerian orbital elements (the widely-published "Paul Schlyter" element
set, epoch 2000-01-01 00:00 UT — see
http://www.stjarnhimlen.se/comp/ppcomp.html for the canonical reference),
solved with a plain two-body Kepler equation (no perturbation terms). This
is a standard, physically-real approximation — NOT random/invented data —
but it is only accurate to roughly 0.5-1 degree for the planets over the
1950-2050 range, and considerably worse for Pluto over long spans. It is
good enough to pick the right zodiac sign the large majority of the time
and to demonstrate/exercise the entire pipeline without any native
dependency, but it is NOT the production data source.

Houses are whole-sign only (house 1 = the Ascendant's entire sign, not a
Placidus cusp) — a real, commonly used house system, just a simpler one
than Placidus. The Ascendant/Midheaven formulas themselves are the same
spherical-astronomy formulas any provider would use (GMST + obliquity of
the ecliptic + the standard Ascendant/MC equations; Meeus, *Astronomical
Algorithms*, ch. 7 & 12) and are not an approximation in the same sense.

Set ASTROLOGY_PROVIDER=swisseph in production. See SwissEphAstrologyProvider
and the README licensing note before an App Store release.
"""

import math
from datetime import datetime, timezone

from app.models.enums import CelestialBody
from app.services.astrology.models import ChartAngles, NatalChartData, PlanetPosition
from app.services.astrology.provider import AstrologyProvider

EPOCH = datetime(2000, 1, 1, 0, 0, 0, tzinfo=timezone.utc)

# (base, rate_per_day), degrees unless noted. See module docstring for source.
_ELEMENTS: dict[CelestialBody, dict[str, tuple[float, float]]] = {
    CelestialBody.sun: dict(
        N=(0.0, 0.0), i=(0.0, 0.0), w=(282.9404, 4.70935e-5),
        a=(1.000000, 0.0), e=(0.016709, -1.151e-9), M=(356.0470, 0.9856002585),
    ),
    CelestialBody.moon: dict(
        N=(125.1228, -0.0529538083), i=(5.1454, 0.0), w=(318.0634, 0.1643573223),
        a=(60.2666, 0.0), e=(0.054900, 0.0), M=(115.3654, 13.0649929509),
    ),
    CelestialBody.mercury: dict(
        N=(48.3313, 3.24587e-5), i=(7.0047, 5.00e-8), w=(29.1241, 1.01444e-5),
        a=(0.387098, 0.0), e=(0.205635, 5.59e-10), M=(168.6562, 4.0923344368),
    ),
    CelestialBody.venus: dict(
        N=(76.6799, 2.46590e-5), i=(3.3946, 2.75e-8), w=(54.8910, 1.38374e-5),
        a=(0.723330, 0.0), e=(0.006773, -1.302e-9), M=(48.0052, 1.6021302244),
    ),
    CelestialBody.mars: dict(
        N=(49.5574, 2.11081e-5), i=(1.8497, -1.78e-8), w=(286.5016, 2.92961e-5),
        a=(1.523688, 0.0), e=(0.093405, 2.516e-9), M=(18.6021, 0.5240207766),
    ),
    CelestialBody.jupiter: dict(
        N=(100.4542, 2.76854e-5), i=(1.3030, -1.557e-7), w=(273.8777, 1.64505e-5),
        a=(5.20256, 0.0), e=(0.048498, 4.469e-9), M=(19.8950, 0.0830853001),
    ),
    CelestialBody.saturn: dict(
        N=(113.6634, 2.38980e-5), i=(2.4886, -1.081e-7), w=(339.3939, 2.97661e-5),
        a=(9.55475, 0.0), e=(0.055546, -9.499e-9), M=(316.9670, 0.0334442282),
    ),
    CelestialBody.uranus: dict(
        N=(74.0005, 1.3978e-5), i=(0.7733, 1.9e-8), w=(96.6612, 3.0565e-5),
        a=(19.18171, -1.55e-8), e=(0.047318, 7.45e-9), M=(142.5905, 0.011725806),
    ),
    CelestialBody.neptune: dict(
        N=(131.7806, 3.0173e-5), i=(1.7700, -2.55e-7), w=(272.8461, -6.027e-6),
        a=(30.05826, 3.313e-8), e=(0.008606, 2.15e-9), M=(260.2471, 0.005995147),
    ),
    # Pluto: plain two-body J2000 osculating elements (JPL), not Schlyter's
    # empirical series — adequate only for coarse sign placement.
    CelestialBody.pluto: dict(
        N=(110.30, 0.0), i=(17.16, 0.0), w=(113.76, 0.0),
        a=(39.48, 0.0), e=(0.2488, 0.0), M=(14.86, 360.0 / (247.94 * 365.25)),
    ),
}


def _normalize_degrees(value: float) -> float:
    remainder = value % 360
    return remainder + 360 if remainder < 0 else remainder


def _days_since_epoch(moment_utc: datetime) -> float:
    if moment_utc.tzinfo is None:
        moment_utc = moment_utc.replace(tzinfo=timezone.utc)
    return (moment_utc - EPOCH).total_seconds() / 86400.0


def _solve_kepler(mean_anomaly_deg: float, eccentricity: float, tolerance: float = 1e-6) -> float:
    """Eccentric anomaly (radians) via Newton's method."""
    m = math.radians(mean_anomaly_deg % 360)
    e = eccentricity
    ecc_anomaly = m + e * math.sin(m) * (1.0 + e * math.cos(m))
    for _ in range(30):
        delta = (ecc_anomaly - e * math.sin(ecc_anomaly) - m) / (1 - e * math.cos(ecc_anomaly))
        ecc_anomaly -= delta
        if abs(delta) < tolerance:
            break
    return ecc_anomaly


def _orbital_position(elements: dict[str, tuple[float, float]], days: float) -> tuple[float, float, float]:
    """Rectangular ecliptic coordinates (x, y, z) of a body around its orbit
    focus (the Sun for planets, Earth for the Moon) at `days` since epoch."""
    node = math.radians(elements["N"][0] + elements["N"][1] * days)
    inclination = math.radians(elements["i"][0] + elements["i"][1] * days)
    perihelion = math.radians(elements["w"][0] + elements["w"][1] * days)
    semi_major_axis = elements["a"][0] + elements["a"][1] * days
    eccentricity = elements["e"][0] + elements["e"][1] * days
    mean_anomaly = elements["M"][0] + elements["M"][1] * days

    ecc_anomaly = _solve_kepler(mean_anomaly, eccentricity)
    x_orbit = semi_major_axis * (math.cos(ecc_anomaly) - eccentricity)
    y_orbit = semi_major_axis * (math.sqrt(1 - eccentricity ** 2) * math.sin(ecc_anomaly))
    true_anomaly = math.atan2(y_orbit, x_orbit)
    radius = math.sqrt(x_orbit ** 2 + y_orbit ** 2)

    argument = true_anomaly + perihelion
    x = radius * (math.cos(node) * math.cos(argument) - math.sin(node) * math.sin(argument) * math.cos(inclination))
    y = radius * (math.sin(node) * math.cos(argument) + math.cos(node) * math.sin(argument) * math.cos(inclination))
    z = radius * (math.sin(argument) * math.sin(inclination))
    return x, y, z


def _geocentric_longitude(body: CelestialBody, days: float, sun_xyz: tuple[float, float, float]) -> float:
    if body == CelestialBody.sun:
        return _normalize_degrees(math.degrees(math.atan2(sun_xyz[1], sun_xyz[0])))
    if body == CelestialBody.moon:
        x, y, _z = _orbital_position(_ELEMENTS[body], days)  # already geocentric
        return _normalize_degrees(math.degrees(math.atan2(y, x)))
    xh, yh, _zh = _orbital_position(_ELEMENTS[body], days)
    x, y = xh + sun_xyz[0], yh + sun_xyz[1]
    return _normalize_degrees(math.degrees(math.atan2(y, x)))


def _julian_day(moment_utc: datetime) -> float:
    if moment_utc.tzinfo is None:
        moment_utc = moment_utc.replace(tzinfo=timezone.utc)
    moment_utc = moment_utc.astimezone(timezone.utc)
    year, month = moment_utc.year, moment_utc.month
    day_fraction = moment_utc.day + (moment_utc.hour + moment_utc.minute / 60 + moment_utc.second / 3600) / 24
    if month <= 2:
        year -= 1
        month += 12
    a = math.floor(year / 100)
    b = 2 - a + math.floor(a / 4)
    return math.floor(365.25 * (year + 4716)) + math.floor(30.6001 * (month + 1)) + day_fraction + b - 1524.5


def _greenwich_mean_sidereal_time(julian_day: float) -> float:
    t = (julian_day - 2451545.0) / 36525.0
    theta0 = (
        280.46061837
        + 360.98564736629 * (julian_day - 2451545.0)
        + 0.000387933 * t * t
        - (t ** 3) / 38710000.0
    )
    return _normalize_degrees(theta0)


def _obliquity_of_ecliptic(julian_day: float) -> float:
    t = (julian_day - 2451545.0) / 36525.0
    return 23.439291 - 0.0130042 * t - 0.00000016 * t * t + 0.000000504 * t ** 3


def _ascendant_longitude(julian_day: float, latitude: float, longitude: float) -> float:
    gmst = _greenwich_mean_sidereal_time(julian_day)
    ramc = math.radians(_normalize_degrees(gmst + longitude))
    obliquity = math.radians(_obliquity_of_ecliptic(julian_day))
    lat = math.radians(latitude)

    y = math.cos(ramc)
    x = -(math.tan(lat) * math.sin(obliquity) + math.cos(obliquity) * math.sin(ramc))
    return _normalize_degrees(math.degrees(math.atan2(y, x)))


def _midheaven_longitude(julian_day: float, longitude: float) -> float:
    gmst = _greenwich_mean_sidereal_time(julian_day)
    ramc = math.radians(_normalize_degrees(gmst + longitude))
    obliquity = math.radians(_obliquity_of_ecliptic(julian_day))
    return _normalize_degrees(math.degrees(math.atan2(math.sin(ramc), math.cos(ramc) * math.cos(obliquity))))


def _whole_sign_houses(ascendant_longitude: float) -> list[float]:
    ascendant_sign_index = int(ascendant_longitude // 30)
    return [((ascendant_sign_index + house) % 12) * 30.0 for house in range(12)]


class MockAstrologyProvider(AstrologyProvider):
    name = "mock"

    def get_planetary_positions(self, moment_utc: datetime) -> list[PlanetPosition]:
        days = _days_since_epoch(moment_utc)
        sun_xyz = _orbital_position(_ELEMENTS[CelestialBody.sun], days)

        positions = []
        for body in CelestialBody:
            longitude = _geocentric_longitude(body, days, sun_xyz)
            positions.append(
                PlanetPosition(body=body, longitude=longitude, is_retrograde=self._is_retrograde(body, moment_utc))
            )
        return positions

    def _is_retrograde(self, body: CelestialBody, moment_utc: datetime) -> bool:
        if body == CelestialBody.sun:
            return False  # the Sun is never retrograde
        from datetime import timedelta

        days_now = _days_since_epoch(moment_utc)
        days_later = _days_since_epoch(moment_utc + timedelta(hours=6))
        sun_now = _orbital_position(_ELEMENTS[CelestialBody.sun], days_now)
        sun_later = _orbital_position(_ELEMENTS[CelestialBody.sun], days_later)
        lon_now = _geocentric_longitude(body, days_now, sun_now)
        lon_later = _geocentric_longitude(body, days_later, sun_later)
        delta = ((lon_later - lon_now + 180) % 360) - 180
        return delta < 0

    def calculate_natal_chart(
        self,
        birth_datetime_utc: datetime,
        latitude: float | None,
        longitude: float | None,
        house_system: str = "placidus",
    ) -> NatalChartData:
        planets = self.get_planetary_positions(birth_datetime_utc)

        if latitude is not None and longitude is not None:
            jd = _julian_day(birth_datetime_utc)
            ascendant = _ascendant_longitude(jd, latitude, longitude)
            midheaven = _midheaven_longitude(jd, longitude)
            angles = ChartAngles(ascendant_longitude=ascendant, midheaven_longitude=midheaven)
            houses = _whole_sign_houses(ascendant)
            used_house_system = "whole_sign"
        else:
            angles = ChartAngles()
            houses = None
            used_house_system = "none"

        return NatalChartData(
            planets=planets,
            angles=angles,
            house_system=used_house_system,
            houses=houses,
            provider=self.name,
            is_mock_data=True,
        )
