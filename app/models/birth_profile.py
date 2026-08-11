from __future__ import annotations

import uuid
from datetime import date as date_, time as time_

from sqlalchemy import Boolean, Date, Float, ForeignKey, String, Time, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.db_enum import db_enum
from app.models.enums import ZodiacSign
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class BirthProfile(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """The birth data behind a user's personalization, kept separate from
    `User` because it's the one place actual personal data (birth
    date/time/place) lives — easy to isolate for privacy/export/deletion
    purposes.

    `moon_sign` and `ascendant_sign` are denormalized caches of what's on
    the natal chart, kept here so `GET /me/profile` never needs a join just
    to answer "what's my moon sign" — they're overwritten every time the
    natal chart is (re)calculated and must never be treated as a second
    source of truth.
    """

    __tablename__ = "birth_profiles"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    birth_date: Mapped[date_] = mapped_column(Date, nullable=False)
    birth_time: Mapped[time_ | None] = mapped_column(Time, nullable=True)
    birth_time_known: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    birth_city: Mapped[str] = mapped_column(String(255), nullable=False)
    birth_country: Mapped[str | None] = mapped_column(String(255), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)

    zodiac_sign: Mapped[ZodiacSign] = mapped_column(db_enum(ZodiacSign, 20), nullable=False)
    moon_sign: Mapped[ZodiacSign | None] = mapped_column(db_enum(ZodiacSign, 20), nullable=True)
    ascendant_sign: Mapped[ZodiacSign | None] = mapped_column(db_enum(ZodiacSign, 20), nullable=True)

    user: Mapped["User"] = relationship(back_populates="birth_profile")

    @property
    def has_precise_birth_time(self) -> bool:
        return self.birth_time_known and self.birth_time is not None and self.latitude is not None
