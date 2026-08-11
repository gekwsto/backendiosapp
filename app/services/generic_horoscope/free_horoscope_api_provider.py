"""Live GenericHoroscopeProvider backed by freehoroscopeapi.com.

Verified against the real API before writing this (see
scripts/test_free_horoscope_api.py and the milestone report) — actual
contract, not assumed from docs:

    GET https://freehoroscopeapi.com/api/v1/get-horoscope/daily?sign=aries
    200 -> {"data": {"date": "2026-08-11", "period": "daily",
                      "sign": "Aries", "horoscope": "<free text>"}}
    400 -> {"error": "Invalid sign: ..."} / {"error": "Missing required query parameter: sign"}
    404 -> {"error": "Not found"}

No API key required. `sign` is case-insensitive on the way in; the API
always echoes it back capitalized ("Aries") regardless of the case sent.

The API returns exactly one flat `horoscope` string — no separate
title/summary/prediction. Rather than inventing a truncated "summary",
`summary` and `prediction` are both set to that same text; TodayView's
existing `HoroscopeCard` already clips long text via `.lineLimit(4)`, so
there's no need to fabricate a shorter version server-side.

Only iPhone -> AstroMe backend -> freehoroscopeapi.com — the iOS app never
calls this (or any external horoscope source) directly; see
GenericHoroscopeProvider's own docstring.
"""

import logging
import re

import httpx

from app.core.config import get_settings
from app.models.enums import HoroscopePeriod, Language, ZodiacSign
from app.services.generic_horoscope.provider import GenericHoroscopeProvider, GenericHoroscopeText

logger = logging.getLogger(__name__)

_MAX_TEXT_LENGTH = 4000
_TITLES = {
    Language.el: "Η πρόβλεψη της ημέρας",
    Language.en: "Today's horoscope",
}


class FreeHoroscopeAPIError(Exception):
    """Raised for any failure talking to/parsing freehoroscopeapi.com —
    timeout, DNS/network error, non-200, invalid JSON, missing/empty
    content, or a response that doesn't match the sign/period requested.
    Callers (generic_horoscope_service) catch this to run the fallback
    chain; it is never allowed to propagate into a 500."""


class FreeHoroscopeAPIProvider(GenericHoroscopeProvider):
    """Implements the same `GenericHoroscopeProvider` interface as
    `MockGenericHoroscopeProvider` — nothing else in the backend (the
    lazy-cache service, the nightly job, the API route) needs to know or
    care which one is active; see `factory.get_generic_horoscope_provider`.

    Deliberately synchronous (like `ExternalGenericHoroscopeProvider` and
    every DB-facing service in this codebase — SQLAlchemy's `Session` is
    sync throughout): `GET /horoscope/daily/{sign}` is a plain `def` route,
    which FastAPI/Starlette already runs in a worker thread pool, so a
    blocking `httpx.Client` call here does not block the asyncio event
    loop. Introducing `async def` here would mean threading async through
    the route and the sync `Session`-based service layer for no real
    benefit.
    """

    name = "freehoroscopeapi"

    def __init__(self, client: httpx.Client | None = None) -> None:
        settings = get_settings()
        self._owns_client = client is None
        self._client = client or httpx.Client(
            base_url=settings.FREE_HOROSCOPE_API_BASE_URL,
            timeout=httpx.Timeout(
                connect=settings.FREE_HOROSCOPE_API_CONNECT_TIMEOUT_SECONDS,
                read=settings.FREE_HOROSCOPE_API_READ_TIMEOUT_SECONDS,
                write=settings.FREE_HOROSCOPE_API_CONNECT_TIMEOUT_SECONDS,
                pool=settings.FREE_HOROSCOPE_API_CONNECT_TIMEOUT_SECONDS,
            ),
        )

    def __del__(self) -> None:
        if self._owns_client:
            self._client.close()

    def get_horoscope(self, sign: ZodiacSign, period: HoroscopePeriod, language: Language) -> GenericHoroscopeText:
        payload = self._fetch(sign, period)
        return self._normalize(payload, sign=sign, period=period, language=language)

    def _fetch(self, sign: ZodiacSign, period: HoroscopePeriod) -> dict:
        logger.info("EXTERNAL CALL -> freehoroscopeapi.com sign=%s period=%s", sign.value, period.value)
        try:
            response = self._client.get(f"/api/v1/get-horoscope/{period.value}", params={"sign": sign.value})
        except httpx.TimeoutException as exc:
            raise FreeHoroscopeAPIError(f"freehoroscopeapi.com timed out for sign={sign.value}") from exc
        except httpx.RequestError as exc:
            # DNS failure, connection refused, TLS error, etc.
            raise FreeHoroscopeAPIError(f"freehoroscopeapi.com request failed for sign={sign.value}: {exc}") from exc

        if response.status_code != 200:
            detail = self._safe_error_detail(response)
            raise FreeHoroscopeAPIError(
                f"freehoroscopeapi.com returned HTTP {response.status_code} for sign={sign.value}: {detail}"
            )

        try:
            body = response.json()
        except ValueError as exc:
            raise FreeHoroscopeAPIError(f"freehoroscopeapi.com returned invalid JSON for sign={sign.value}") from exc

        if not isinstance(body, dict) or not isinstance(body.get("data"), dict):
            raise FreeHoroscopeAPIError(f"freehoroscopeapi.com response missing 'data' object for sign={sign.value}")

        return body["data"]

    @staticmethod
    def _safe_error_detail(response: httpx.Response) -> str:
        try:
            body = response.json()
            if isinstance(body, dict) and isinstance(body.get("error"), str):
                return body["error"]
        except ValueError:
            pass
        return "(no error detail)"

    def _normalize(
        self, data: dict, *, sign: ZodiacSign, period: HoroscopePeriod, language: Language
    ) -> GenericHoroscopeText:
        raw_text = data.get("horoscope")
        if not isinstance(raw_text, str) or not raw_text.strip():
            raise FreeHoroscopeAPIError(f"freehoroscopeapi.com returned empty horoscope text for sign={sign.value}")

        returned_sign = str(data.get("sign", "")).strip().lower()
        if returned_sign != sign.value.lower():
            raise FreeHoroscopeAPIError(
                f"freehoroscopeapi.com returned sign={returned_sign!r} for requested sign={sign.value!r}"
            )

        returned_period = str(data.get("period", "")).strip().lower()
        if returned_period and returned_period != period.value.lower():
            raise FreeHoroscopeAPIError(
                f"freehoroscopeapi.com returned period={returned_period!r} for requested period={period.value!r}"
            )

        text = self._sanitize(raw_text)
        if not text:
            raise FreeHoroscopeAPIError(f"freehoroscopeapi.com horoscope text was empty after sanitizing for sign={sign.value}")

        return GenericHoroscopeText(title=_TITLES.get(language, _TITLES[Language.en]), summary=text, prediction=text)

    @staticmethod
    def _sanitize(text: str) -> str:
        # Collapse runs of whitespace/newlines from the raw API text, and
        # cap length defensively — freehoroscopeapi.com is a third-party
        # dependency with no formal SLA on content shape.
        collapsed = re.sub(r"\s+", " ", text).strip()
        if len(collapsed) > _MAX_TEXT_LENGTH:
            logger.warning("freehoroscopeapi.com horoscope text exceeded %d chars, truncating", _MAX_TEXT_LENGTH)
            collapsed = collapsed[:_MAX_TEXT_LENGTH].rstrip() + "…"
        return collapsed
