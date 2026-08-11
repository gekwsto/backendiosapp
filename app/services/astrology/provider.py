"""The AstrologyProvider abstraction.

Every ephemeris/astrology calculation in this backend goes through this
interface. Nothing else in the codebase (services, API routes, jobs) is
allowed to import `swisseph` or do trigonometry directly — that isolation
is the whole point: swapping the ephemeris source later means writing one
new class here, not touching natal chart / transit / forecast / synastry
services.
"""

from abc import ABC, abstractmethod
from datetime import datetime

from app.services.astrology import aspects
from app.services.astrology.models import AspectData, NatalChartData, PlanetPosition


class AstrologyProvider(ABC):
    name: str

    @abstractmethod
    def get_planetary_positions(self, moment_utc: datetime) -> list[PlanetPosition]:
        """Where each of the 10 bodies sits in the zodiac at a given UTC
        instant. Used both for "today's planetary positions" (moment_utc =
        midnight today) and internally by calculate_natal_chart (moment_utc
        = birth instant)."""
        raise NotImplementedError

    @abstractmethod
    def calculate_natal_chart(
        self,
        birth_datetime_utc: datetime,
        latitude: float | None,
        longitude: float | None,
        house_system: str = "placidus",
    ) -> NatalChartData:
        """Planets are always returned. Ascendant/Midheaven/houses are only
        returned (non-None) when `latitude`/`longitude` are given — a
        provider must never fabricate an Ascendant for an unknown birth
        time/place."""
        raise NotImplementedError

    def calculate_transits(
        self,
        natal_chart: NatalChartData,
        transiting_positions: list[PlanetPosition],
        orb_degrees: float,
    ) -> list[AspectData]:
        """Aspects between *today's* positions and a natal chart. Shared,
        provider-independent geometry — a provider only needs to get planet
        placement right, not reimplement aspect-finding."""
        return aspects.find_aspects_between(
            [(p.body, p.longitude) for p in transiting_positions],
            [(p.body, p.longitude) for p in natal_chart.planets],
            orb_degrees=orb_degrees,
        )

    def calculate_synastry(
        self,
        chart_a: NatalChartData,
        chart_b: NatalChartData,
        orb_degrees: float,
    ) -> list[AspectData]:
        """Cross-chart aspects between two people's natal charts."""
        return aspects.find_aspects_between(
            [(p.body, p.longitude) for p in chart_a.planets],
            [(p.body, p.longitude) for p in chart_b.planets],
            orb_degrees=orb_degrees,
        )

    def calculate_natal_aspects(self, natal_chart: NatalChartData, orb_degrees: float) -> list[AspectData]:
        """Aspects between bodies within the same chart (e.g. natal Venus
        trine natal Moon)."""
        return aspects.find_aspects_within(
            [(p.body, p.longitude) for p in natal_chart.planets],
            orb_degrees=orb_degrees,
        )
