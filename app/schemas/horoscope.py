from datetime import date

from pydantic import BaseModel, ConfigDict

from app.models.enums import HoroscopePeriod, Language, ZodiacSign


class HoroscopeOut(BaseModel):
    sign: ZodiacSign
    period: HoroscopePeriod
    date: date
    language: Language
    title: str
    summary: str
    prediction: str
    # True only when every live/lazy fetch failed today and this is the
    # most recent previously-cached row instead (see
    # generic_horoscope_service's fallback chain) — `date` above still
    # reflects that row's own true date, never relabeled as today.
    # Backward-compatible addition: older/other clients that don't know
    # this field simply ignore it.
    is_stale: bool = False

    model_config = ConfigDict(
        from_attributes=True,
        json_schema_extra={
            "example": {
                "sign": "leo",
                "period": "daily",
                "date": "2026-08-12",
                "language": "el",
                "title": "Η πρόβλεψη της ημέρας",
                "summary": "Μια μέρα που ευνοεί τη σύνδεση με τους ανθρώπους γύρω σου.",
                "prediction": "Είναι καλή στιγμή να ανοιχτείς συναισθηματικά σήμερα.",
                "is_stale": False,
            }
        },
    )
