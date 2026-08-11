from datetime import datetime, timezone

from app.models.enums import CelestialBody, ZodiacSign
from app.services.astrology.mock_provider import MockAstrologyProvider
from app.services.zodiac_dates import zodiac_sign_for_date


def test_get_planetary_positions_returns_all_ten_bodies():
    provider = MockAstrologyProvider()
    positions = provider.get_planetary_positions(datetime(2026, 8, 12, 12, 0, tzinfo=timezone.utc))
    assert {p.body for p in positions} == set(CelestialBody)
    for position in positions:
        assert 0 <= position.longitude < 360


def test_sun_sign_matches_zodiac_calendar_on_reference_dates():
    provider = MockAstrologyProvider()
    for year, month, day in [(2024, 1, 1), (2024, 4, 1), (2024, 7, 15), (2024, 10, 31), (2024, 12, 25)]:
        moment = datetime(year, month, day, 12, 0, tzinfo=timezone.utc)
        positions = provider.get_planetary_positions(moment)
        sun = next(p for p in positions if p.body == CelestialBody.sun)
        expected = zodiac_sign_for_date(moment.date())
        assert sun.sign == expected, f"{moment.date()}: expected {expected}, got {sun.sign}"


def test_natal_chart_without_birth_place_has_no_ascendant_or_houses():
    provider = MockAstrologyProvider()
    chart = provider.calculate_natal_chart(
        birth_datetime_utc=datetime(1994, 7, 16, 12, 0, tzinfo=timezone.utc), latitude=None, longitude=None
    )
    assert chart.angles.ascendant_longitude is None
    assert chart.houses is None
    assert len(chart.planets) == 10


def test_natal_chart_with_birth_place_has_ascendant_and_whole_sign_houses():
    provider = MockAstrologyProvider()
    chart = provider.calculate_natal_chart(
        birth_datetime_utc=datetime(1994, 7, 16, 11, 30, tzinfo=timezone.utc), latitude=37.9838, longitude=23.7275
    )
    assert chart.angles.ascendant_longitude is not None
    assert chart.houses is not None
    assert len(chart.houses) == 12
    # Whole-sign: every cusp lands exactly on a 30-degree sign boundary.
    assert all(cusp % 30 == 0 for cusp in chart.houses)


def test_calculate_natal_aspects_is_deterministic():
    provider = MockAstrologyProvider()
    chart = provider.calculate_natal_chart(
        birth_datetime_utc=datetime(1994, 7, 16, 12, 0, tzinfo=timezone.utc), latitude=None, longitude=None
    )
    first = provider.calculate_natal_aspects(chart, orb_degrees=6.0)
    second = provider.calculate_natal_aspects(chart, orb_degrees=6.0)
    assert [a.to_dict() for a in first] == [a.to_dict() for a in second]
