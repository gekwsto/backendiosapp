from __future__ import annotations

from datetime import date as date_, datetime

from sqlalchemy import Date, DateTime, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.db_enum import db_enum
from app.models.enums import HoroscopePeriod, Language, ZodiacSign
from app.models.mixins import UUIDPrimaryKeyMixin


class DailyGenericHoroscope(UUIDPrimaryKeyMixin, Base):
    """The FREE, non-personalized horoscope: one row per (date, sign,
    period, language). 12 signs x 1 period(daily) x N languages per day —
    never one row per user.
    """

    __tablename__ = "daily_generic_horoscopes"
    __table_args__ = (
        UniqueConstraint("date", "sign", "period", "language", name="uq_generic_horoscope_slot"),
    )

    date: Mapped[date_] = mapped_column(Date, nullable=False)
    sign: Mapped[ZodiacSign] = mapped_column(db_enum(ZodiacSign, 20), nullable=False)
    period: Mapped[HoroscopePeriod] = mapped_column(db_enum(HoroscopePeriod, 10), default=HoroscopePeriod.daily, nullable=False)
    language: Mapped[Language] = mapped_column(db_enum(Language, 2), nullable=False)

    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    prediction: Mapped[str] = mapped_column(Text, nullable=False)

    source_provider: Mapped[str] = mapped_column(String(30), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
