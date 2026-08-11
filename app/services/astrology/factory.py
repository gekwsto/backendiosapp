from functools import lru_cache

from app.core.config import get_settings
from app.services.astrology.provider import AstrologyProvider


@lru_cache
def get_astrology_provider() -> AstrologyProvider:
    settings = get_settings()
    if settings.ASTROLOGY_PROVIDER == "swisseph":
        from app.services.astrology.swisseph_provider import SwissEphAstrologyProvider

        return SwissEphAstrologyProvider()

    from app.services.astrology.mock_provider import MockAstrologyProvider

    return MockAstrologyProvider()
