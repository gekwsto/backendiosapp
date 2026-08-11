from datetime import date, datetime, time
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ZodiacSign


class PartnerIn(BaseModel):
    nickname: str | None = Field(default=None, max_length=100)
    birth_date: date
    birth_time: time | None = None
    knows_birth_time: bool = False
    birth_city: str = Field(min_length=1, max_length=255)
    birth_country: str | None = None
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    timezone: str | None = None


class PartnerOut(BaseModel):
    id: UUID
    nickname: str | None
    birth_date: date
    birth_time: time | None
    birth_time_known: bool
    birth_city: str
    birth_country: str | None
    zodiac_sign: ZodiacSign
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
