from __future__ import annotations

import uuid
from datetime import date as date_, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, JSON, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.db_enum import db_enum
from app.models.enums import ForecastCategory, Language, PersonalizationConfidence
from app.models.mixins import UUIDPrimaryKeyMixin


class DailyPersonalForecast(UUIDPrimaryKeyMixin, Base):
    """A Premium user's personalized reading for one calendar date.
    Generated once (on the nightly job, or on-demand the first time a
    Premium user opens the app that day) and reused for every subsequent
    read of that same date — see PersonalForecastService.
    """

    __tablename__ = "daily_personal_forecasts"
    __table_args__ = (
        UniqueConstraint("user_id", "date", "language", name="uq_personal_forecast_slot"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    date: Mapped[date_] = mapped_column(Date, nullable=False)
    language: Mapped[Language] = mapped_column(db_enum(Language, 2), nullable=False)

    summary: Mapped[str] = mapped_column(Text, nullable=False)
    advice: Mapped[str] = mapped_column(Text, nullable=False)
    lucky_number: Mapped[int] = mapped_column(Integer, nullable=False)
    lucky_color: Mapped[str] = mapped_column(String(50), nullable=False)

    # The exact structured astrology data (transits/aspects) handed to the
    # AI layer — kept for audit/debugging, never re-derived from the text.
    key_transits: Mapped[list] = mapped_column(JSON, nullable=False)
    personalization_confidence: Mapped[PersonalizationConfidence] = mapped_column(
        db_enum(PersonalizationConfidence, 10), nullable=False
    )

    ai_provider: Mapped[str] = mapped_column(String(30), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    scores: Mapped[list["ForecastScore"]] = relationship(
        back_populates="forecast", cascade="all, delete-orphan"
    )

    def score(self, category: ForecastCategory) -> "ForecastScore | None":
        return next((s for s in self.scores if s.category == category), None)


class ForecastScore(UUIDPrimaryKeyMixin, Base):
    """One category's {score, text} pair for a personal forecast. A
    separate table (rather than five columns) so new categories can be
    added without a schema migration touching existing rows.
    """

    __tablename__ = "forecast_scores"
    __table_args__ = (UniqueConstraint("forecast_id", "category", name="uq_forecast_score_category"),)

    forecast_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("daily_personal_forecasts.id", ondelete="CASCADE"), nullable=False
    )
    category: Mapped[ForecastCategory] = mapped_column(db_enum(ForecastCategory, 10), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)

    forecast: Mapped["DailyPersonalForecast"] = relationship(back_populates="scores")
