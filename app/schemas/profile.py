from datetime import date, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import Language, ZodiacSign


class BirthProfileIn(BaseModel):
    birth_date: date
    birth_time: time | None = Field(default=None, description="Local wall-clock time at birth_city.")
    knows_birth_time: bool = False
    birth_city: str = Field(min_length=1, max_length=255)
    birth_country: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    timezone: str | None = Field(default=None, description="IANA time zone identifier, e.g. Europe/Athens.")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "birth_date": "1994-07-16",
                "birth_time": "14:30:00",
                "knows_birth_time": True,
                "birth_city": "Αθήνα",
                "birth_country": "Ελλάδα",
                "latitude": 37.9838,
                "longitude": 23.7275,
                "timezone": "Europe/Athens",
            }
        }
    )


class BirthProfileOut(BaseModel):
    birth_date: date
    birth_time: time | None
    birth_time_known: bool
    birth_city: str
    birth_country: str | None
    timezone: str | None
    zodiac_sign: ZodiacSign
    moon_sign: ZodiacSign | None
    ascendant_sign: ZodiacSign | None

    model_config = ConfigDict(from_attributes=True)


class MeProfileOut(BaseModel):
    user_id: UUID
    locale: Language
    is_premium: bool
    profile: BirthProfileOut | None

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "user_id": "5f8b8b3e-2b7a-4b8e-9b1a-6f6b8b3e2b7a",
                "locale": "el",
                "is_premium": True,
                "profile": {
                    "birth_date": "1994-07-16",
                    "birth_time": "14:30:00",
                    "birth_time_known": True,
                    "birth_city": "Αθήνα",
                    "birth_country": "Ελλάδα",
                    "timezone": "Europe/Athens",
                    "zodiac_sign": "cancer",
                    "moon_sign": "scorpio",
                    "ascendant_sign": "libra",
                },
            }
        }
    )
