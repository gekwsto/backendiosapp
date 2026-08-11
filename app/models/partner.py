from __future__ import annotations

import uuid
from datetime import date as date_, time as time_

from sqlalchemy import Boolean, Date, Float, ForeignKey, String, Time, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.db_enum import db_enum
from app.models.enums import ZodiacSign
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class Partner(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """The other person in a Premium compatibility/synastry comparison.
    Owned by exactly one user; never shared, never linked to a real
    `User` account — this is *this user's* record of someone else's birth
    data, kept only to compute compatibility.
    """

    __tablename__ = "partners"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )

    nickname: Mapped[str | None] = mapped_column(String(100), nullable=True)
    birth_date: Mapped[date_] = mapped_column(Date, nullable=False)
    birth_time: Mapped[time_ | None] = mapped_column(Time, nullable=True)
    birth_time_known: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    birth_city: Mapped[str] = mapped_column(String(255), nullable=False)
    birth_country: Mapped[str | None] = mapped_column(String(255), nullable=True)
    latitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    longitude: Mapped[float | None] = mapped_column(Float, nullable=True)
    timezone: Mapped[str | None] = mapped_column(String(64), nullable=True)

    zodiac_sign: Mapped[ZodiacSign] = mapped_column(db_enum(ZodiacSign, 20), nullable=False)

    user: Mapped["User"] = relationship(back_populates="partners")
    compatibility_reports: Mapped[list["CompatibilityReport"]] = relationship(
        back_populates="partner", cascade="all, delete-orphan"
    )
