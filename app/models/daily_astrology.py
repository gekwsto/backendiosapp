from __future__ import annotations

from datetime import date as date_, datetime

from sqlalchemy import Date, DateTime, JSON, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.models.mixins import UUIDPrimaryKeyMixin


class DailyAstrologyData(UUIDPrimaryKeyMixin, Base):
    """Today's planetary positions, computed exactly once per calendar date
    (see app.jobs.daily_jobs) and reused by every user's transit
    calculation — never recomputed per-user, per-request.
    """

    __tablename__ = "daily_astrology_data"
    __table_args__ = (UniqueConstraint("date", name="uq_daily_astrology_date"),)

    date: Mapped[date_] = mapped_column(Date, nullable=False)
    # [{"body": "venus", "sign": "leo", "longitude": 123.4, "is_retrograde": false}, ...]
    planetary_positions: Mapped[list] = mapped_column(JSON, nullable=False)
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
