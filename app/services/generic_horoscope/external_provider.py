"""Normalizes a third-party horoscope API into GenericHoroscopeText.

Not wired to a specific vendor yet — GENERIC_HOROSCOPE_API_URL/KEY are
generic placeholders. Adapt `_normalize` to whichever provider is chosen;
nothing else in the backend needs to change since callers only ever see
GenericHoroscopeProvider. This still respects "no scraping copyrighted
sites" — only a provider with an actual API/licensing terms should be
plugged in here.
"""

import httpx

from app.core.config import get_settings
from app.models.enums import HoroscopePeriod, Language, ZodiacSign
from app.services.generic_horoscope.provider import GenericHoroscopeProvider, GenericHoroscopeText


class ExternalGenericHoroscopeProvider(GenericHoroscopeProvider):
    name = "external"

    def __init__(self) -> None:
        settings = get_settings()
        if not settings.GENERIC_HOROSCOPE_API_URL:
            raise RuntimeError(
                "GENERIC_HOROSCOPE_PROVIDER=external requires GENERIC_HOROSCOPE_API_URL "
                "(and usually GENERIC_HOROSCOPE_API_KEY) to be set."
            )
        self._url = settings.GENERIC_HOROSCOPE_API_URL
        self._api_key = settings.GENERIC_HOROSCOPE_API_KEY

    def get_horoscope(self, sign: ZodiacSign, period: HoroscopePeriod, language: Language) -> GenericHoroscopeText:
        headers = {"Authorization": f"Bearer {self._api_key}"} if self._api_key else {}
        response = httpx.get(
            self._url,
            params={"sign": sign.value, "period": period.value, "lang": language.value},
            headers=headers,
            timeout=15.0,
        )
        response.raise_for_status()
        return self._normalize(response.json())

    def _normalize(self, payload: dict) -> GenericHoroscopeText:
        return GenericHoroscopeText(
            title=payload.get("title", ""),
            summary=payload.get("summary") or payload.get("description", ""),
            prediction=payload.get("prediction") or payload.get("text", ""),
        )
