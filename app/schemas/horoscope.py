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
            }
        },
    )
