from functools import lru_cache

from app.core.config import get_settings
from app.services.generic_horoscope.provider import GenericHoroscopeProvider


@lru_cache
def get_generic_horoscope_provider() -> GenericHoroscopeProvider:
    settings = get_settings()

    if settings.GENERIC_HOROSCOPE_PROVIDER == "freehoroscopeapi":
        from app.services.generic_horoscope.free_horoscope_api_provider import FreeHoroscopeAPIProvider

        return FreeHoroscopeAPIProvider()

    if settings.GENERIC_HOROSCOPE_PROVIDER == "external":
        from app.services.generic_horoscope.external_provider import ExternalGenericHoroscopeProvider

        return ExternalGenericHoroscopeProvider()

    from app.services.generic_horoscope.mock_provider import MockGenericHoroscopeProvider

    return MockGenericHoroscopeProvider()
