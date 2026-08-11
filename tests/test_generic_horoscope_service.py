"""Tests for the DB-caching/lazy-fetch/fallback layer in front of any
GenericHoroscopeProvider — uses a small in-process fake provider (not real
HTTP) so these stay fast and deterministic; FreeHoroscopeAPIProvider's own
HTTP-layer behavior is covered separately in
test_free_horoscope_api_provider.py."""

from datetime import date, timedelta

import pytest

from app.models.enums import HoroscopePeriod, Language, ZodiacSign
from app.models.horoscope import DailyGenericHoroscope
from app.services.generic_horoscope.provider import GenericHoroscopeProvider, GenericHoroscopeText
from app.services.generic_horoscope_service import (
    GenericHoroscopeUnavailableError,
    fetch_all_daily_horoscopes,
    get_or_create_daily_horoscope,
)

TODAY = date(2026, 8, 11)


class FakeProvider(GenericHoroscopeProvider):
    """`behavior[sign]` may be a `GenericHoroscopeText` (success) or an
    `Exception` instance (raised). Defaults to success for any sign not
    listed. Tracks every call for assertions."""

    name = "fake"

    def __init__(self, behavior: dict | None = None):
        self.behavior = behavior or {}
        self.calls: list[ZodiacSign] = []

    def get_horoscope(self, sign: ZodiacSign, period: HoroscopePeriod, language: Language) -> GenericHoroscopeText:
        self.calls.append(sign)
        outcome = self.behavior.get(sign, GenericHoroscopeText(title="T", summary="S", prediction=f"Prediction for {sign.value}"))
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def test_lazy_fetch_calls_provider_when_no_db_record_exists(db_session):
    provider = FakeProvider()
    record = get_or_create_daily_horoscope(db_session, ZodiacSign.aries, for_date=TODAY, provider=provider)

    assert record.sign == ZodiacSign.aries
    assert record.date == TODAY
    assert provider.calls == [ZodiacSign.aries]


def test_cached_response_never_calls_provider_again(db_session):
    provider = FakeProvider()
    get_or_create_daily_horoscope(db_session, ZodiacSign.leo, for_date=TODAY, provider=provider)
    assert len(provider.calls) == 1

    get_or_create_daily_horoscope(db_session, ZodiacSign.leo, for_date=TODAY, provider=provider)
    assert len(provider.calls) == 1  # no second external call


def test_no_duplicate_row_for_same_date_sign_period_language(db_session):
    provider = FakeProvider()
    get_or_create_daily_horoscope(db_session, ZodiacSign.pisces, for_date=TODAY, provider=provider)
    get_or_create_daily_horoscope(db_session, ZodiacSign.pisces, for_date=TODAY, provider=provider)

    rows = db_session.query(DailyGenericHoroscope).filter_by(date=TODAY, sign=ZodiacSign.pisces).all()
    assert len(rows) == 1


def test_provider_failure_falls_back_to_latest_older_cached_row(db_session):
    yesterday = TODAY - timedelta(days=1)
    working_provider = FakeProvider()
    get_or_create_daily_horoscope(db_session, ZodiacSign.virgo, for_date=yesterday, provider=working_provider)

    failing_provider = FakeProvider({ZodiacSign.virgo: RuntimeError("upstream down")})
    record = get_or_create_daily_horoscope(db_session, ZodiacSign.virgo, for_date=TODAY, provider=failing_provider)

    assert record.date == yesterday  # served as-is, not relabeled as today


def test_provider_failure_with_no_cache_and_no_fallback_raises_unavailable(db_session):
    failing_provider = FakeProvider({ZodiacSign.gemini: RuntimeError("upstream down")})
    with pytest.raises(GenericHoroscopeUnavailableError):
        get_or_create_daily_horoscope(db_session, ZodiacSign.gemini, for_date=TODAY, provider=failing_provider)


def test_batch_fetch_partial_failure_saves_successful_signs_and_reports_failed(db_session):
    behavior = {ZodiacSign.scorpio: RuntimeError("boom"), ZodiacSign.cancer: RuntimeError("boom")}
    provider = FakeProvider(behavior)

    result = fetch_all_daily_horoscopes(db_session, for_date=TODAY, provider=provider)

    assert set(result["failed"]) == {"scorpio", "cancer"}
    assert len(result["succeeded"]) == 10
    assert "aries" in result["succeeded"]

    saved_signs = {row.sign for row in db_session.query(DailyGenericHoroscope).filter_by(date=TODAY).all()}
    assert ZodiacSign.aries in saved_signs
    assert ZodiacSign.scorpio not in saved_signs
    assert ZodiacSign.cancer not in saved_signs


def test_batch_fetch_retries_failed_signs_once(db_session):
    call_counts: dict[ZodiacSign, int] = {}

    class FlakyProvider(GenericHoroscopeProvider):
        name = "flaky"

        def get_horoscope(self, sign, period, language):
            call_counts[sign] = call_counts.get(sign, 0) + 1
            if sign == ZodiacSign.taurus and call_counts[sign] == 1:
                raise RuntimeError("transient failure")
            return GenericHoroscopeText(title="T", summary="S", prediction=f"p-{sign.value}")

    result = fetch_all_daily_horoscopes(db_session, for_date=TODAY, provider=FlakyProvider())

    assert "taurus" in result["succeeded"]
    assert result["failed"] == []
    assert call_counts[ZodiacSign.taurus] == 2  # first attempt failed, retry succeeded


def test_batch_fetch_skips_already_cached_signs_without_calling_provider(db_session):
    seed_provider = FakeProvider()
    get_or_create_daily_horoscope(db_session, ZodiacSign.aquarius, for_date=TODAY, provider=seed_provider)

    tracking_provider = FakeProvider()
    result = fetch_all_daily_horoscopes(db_session, for_date=TODAY, provider=tracking_provider)

    assert "aquarius" in result["already_cached"]
    assert ZodiacSign.aquarius not in tracking_provider.calls
