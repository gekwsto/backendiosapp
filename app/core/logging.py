import logging

from app.core.config import get_settings


def configure_logging() -> None:
    """Structured-enough logging for a single-process API.

    PRIVACY: never log a full BirthProfile/Partner/User object or request
    body — birth date/time/place is personal data. Log identifiers
    (user.id) and event names, not payloads.
    """
    settings = get_settings()
    logging.basicConfig(
        level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
