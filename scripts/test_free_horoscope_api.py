"""Manual live-integration check for freehoroscopeapi.com — talks to the
*real* third-party API (no mocking, no backend/DB required), fetching all
12 signs through the same FreeHoroscopeAPIProvider the backend uses. Not
part of the pytest suite (pytest only ever exercises this provider against
httpx.MockTransport — see tests/test_free_horoscope_api_provider.py).

Run:
    python -m scripts.test_free_horoscope_api

Never prints secrets (there is no API key for this provider) or full raw
payloads — just per-sign status/length and a couple of short previews.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ.setdefault("GENERIC_HOROSCOPE_PROVIDER", "freehoroscopeapi")
os.environ.setdefault("ASTROLOGY_PROVIDER", "mock")
os.environ.setdefault("AI_PROVIDER", "mock")

from app.models.enums import HoroscopePeriod, Language, ZodiacSign  # noqa: E402
from app.services.generic_horoscope.free_horoscope_api_provider import (  # noqa: E402
    FreeHoroscopeAPIError,
    FreeHoroscopeAPIProvider,
)


def main() -> int:
    provider = FreeHoroscopeAPIProvider()
    results: list[tuple[ZodiacSign, bool, str]] = []
    previews: list[tuple[ZodiacSign, str]] = []

    for sign in ZodiacSign:
        try:
            text = provider.get_horoscope(sign, HoroscopePeriod.daily, Language.en)
            results.append((sign, True, f"{len(text.prediction)} chars"))
            if len(previews) < 2:
                previews.append((sign, text.prediction))
        except FreeHoroscopeAPIError as exc:
            results.append((sign, False, str(exc)))

    label_width = max(len(sign.name) for sign in ZodiacSign)
    for sign, ok, detail in results:
        status = "OK  " if ok else "FAIL"
        print(f"{sign.name.capitalize():<{label_width + 1}} {status} {detail}")

    succeeded = sum(1 for _, ok, _ in results if ok)
    print(f"\nSummary:\n{succeeded}/{len(results)} fetched successfully")

    if previews:
        print("\nSample previews:")
        for sign, text in previews:
            snippet = text if len(text) <= 220 else text[:217] + "..."
            print(f"\n[{sign.name.capitalize()}]\n{snippet}")

    return 0 if succeeded == len(results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
