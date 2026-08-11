"""Unit tests for FreeHoroscopeAPIProvider — all HTTP is mocked via
httpx.MockTransport (no real network calls); see
scripts/test_free_horoscope_api.py for the live integration check."""

import httpx
import pytest

from app.models.enums import HoroscopePeriod, Language, ZodiacSign
from app.services.generic_horoscope.free_horoscope_api_provider import (
    FreeHoroscopeAPIError,
    FreeHoroscopeAPIProvider,
)


def _provider(handler) -> FreeHoroscopeAPIProvider:
    client = httpx.Client(transport=httpx.MockTransport(handler), base_url="https://freehoroscopeapi.com")
    return FreeHoroscopeAPIProvider(client=client)


def _success_handler(request: httpx.Request) -> httpx.Response:
    sign = request.url.params["sign"]
    return httpx.Response(
        200,
        json={"data": {"date": "2026-08-11", "period": "daily", "sign": sign.capitalize(), "horoscope": f"A fine day for {sign}."}},
    )


def test_successful_response_is_parsed_into_generic_horoscope_text():
    provider = _provider(_success_handler)
    text = provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)
    assert "aries" in text.prediction.lower()
    assert text.summary == text.prediction
    assert text.title


@pytest.mark.parametrize("sign", list(ZodiacSign))
def test_all_twelve_zodiac_signs_map_correctly(sign: ZodiacSign):
    provider = _provider(_success_handler)
    text = provider.get_horoscope(sign, HoroscopePeriod.daily, Language.en)
    assert sign.value in text.prediction.lower()


def test_timeout_raises_free_horoscope_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectTimeout("timed out", request=request)

    provider = _provider(handler)
    with pytest.raises(FreeHoroscopeAPIError):
        provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)


def test_network_error_raises_free_horoscope_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("DNS failure", request=request)

    provider = _provider(handler)
    with pytest.raises(FreeHoroscopeAPIError):
        provider.get_horoscope(ZodiacSign.leo, HoroscopePeriod.daily, Language.en)


def test_non_200_response_raises_free_horoscope_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, json={"error": "Invalid sign: bogus"})

    provider = _provider(handler)
    with pytest.raises(FreeHoroscopeAPIError, match="Invalid sign"):
        provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)


def test_malformed_json_raises_free_horoscope_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, content=b"not json at all")

    provider = _provider(handler)
    with pytest.raises(FreeHoroscopeAPIError):
        provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)


def test_missing_data_key_raises_free_horoscope_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"unexpected": True})

    provider = _provider(handler)
    with pytest.raises(FreeHoroscopeAPIError):
        provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)


def test_empty_horoscope_text_raises_free_horoscope_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"date": "2026-08-11", "period": "daily", "sign": "Aries", "horoscope": "   "}})

    provider = _provider(handler)
    with pytest.raises(FreeHoroscopeAPIError):
        provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)


def test_wrong_returned_sign_raises_free_horoscope_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        # Requested aries, API (hypothetically, buggy) echoes a different sign.
        return httpx.Response(200, json={"data": {"date": "2026-08-11", "period": "daily", "sign": "Leo", "horoscope": "text"}})

    provider = _provider(handler)
    with pytest.raises(FreeHoroscopeAPIError, match="sign"):
        provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)


def test_wrong_returned_period_raises_free_horoscope_api_error():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"date": "2026-08-11", "period": "weekly", "sign": "Aries", "horoscope": "text"}})

    provider = _provider(handler)
    with pytest.raises(FreeHoroscopeAPIError, match="period"):
        provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)


def test_whitespace_is_sanitized():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"data": {"date": "2026-08-11", "period": "daily", "sign": "Aries", "horoscope": "Line one.\n\n  Line   two.  "}},
        )

    provider = _provider(handler)
    text = provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)
    assert text.prediction == "Line one. Line two."


def test_overly_long_text_is_truncated():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"data": {"date": "2026-08-11", "period": "daily", "sign": "Aries", "horoscope": "x" * 5000}})

    provider = _provider(handler)
    text = provider.get_horoscope(ZodiacSign.aries, HoroscopePeriod.daily, Language.en)
    assert len(text.prediction) <= 4001  # 4000 chars + the truncation ellipsis
