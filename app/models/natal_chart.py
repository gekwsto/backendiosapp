from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.db_enum import db_enum
from app.models.enums import AspectType, CelestialBody, PersonalizationConfidence, ZodiacSign
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class NatalChart(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """One user's natal chart. Recalculated (in place, same row) whenever
    their birth details change — see NatalChartService.recalculate.
    """

    __tablename__ = "natal_charts"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    house_system: Mapped[str] = mapped_column(String(20), default="placidus", nullable=False)
    ascendant_sign: Mapped[ZodiacSign | None] = mapped_column(db_enum(ZodiacSign, 20), nullable=True)
    ascendant_degree: Mapped[float | None] = mapped_column(Float, nullable=True)
    midheaven_sign: Mapped[ZodiacSign | None] = mapped_column(db_enum(ZodiacSign, 20), nullable=True)
    midheaven_degree: Mapped[float | None] = mapped_column(Float, nullable=True)

    personalization_confidence: Mapped[PersonalizationConfidence] = mapped_column(
        db_enum(PersonalizationConfidence, 10), default=PersonalizationConfidence.partial, nullable=False
    )
    provider: Mapped[str] = mapped_column(String(30), nullable=False)
    is_mock_data: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    calculated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    user: Mapped["User"] = relationship(back_populates="natal_chart")
    planets: Mapped[list["NatalPlanet"]] = relationship(
        back_populates="natal_chart", cascade="all, delete-orphan", order_by="NatalPlanet.body"
    )
    aspects: Mapped[list["NatalAspect"]] = relationship(
        back_populates="natal_chart", cascade="all, delete-orphan"
    )

    def placement(self, body: CelestialBody) -> "NatalPlanet | None":
        return next((p for p in self.planets if p.body == body), None)


class NatalPlanet(UUIDPrimaryKeyMixin, Base):
    """Where one celestial body sat in the zodiac at the moment of birth."""

    __tablename__ = "natal_planets"
    __table_args__ = (UniqueConstraint("natal_chart_id", "body", name="uq_natal_planet_chart_body"),)

    natal_chart_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("natal_charts.id", ondelete="CASCADE"), nullable=False
    )
    body: Mapped[CelestialBody] = mapped_column(db_enum(CelestialBody, 10), nullable=False)
    sign: Mapped[ZodiacSign] = mapped_column(db_enum(ZodiacSign, 20), nullable=False)
    degree_in_sign: Mapped[float] = mapped_column(Float, nullable=False)
    longitude: Mapped[float] = mapped_column(Float, nullable=False)
    house: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_retrograde: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    natal_chart: Mapped["NatalChart"] = relationship(back_populates="planets")


class NatalAspect(UUIDPrimaryKeyMixin, Base):
    """A natal-to-natal aspect (e.g. "Venus trine Moon"), precomputed once
    per chart so the personalized-forecast pipeline never has to redo this
    geometry — it just filters these rows against today's transits.
    """

    __tablename__ = "natal_aspects"

    natal_chart_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("natal_charts.id", ondelete="CASCADE"), nullable=False
    )
    body_a: Mapped[CelestialBody] = mapped_column(db_enum(CelestialBody, 10), nullable=False)
    body_b: Mapped[CelestialBody] = mapped_column(db_enum(CelestialBody, 10), nullable=False)
    aspect_type: Mapped[AspectType] = mapped_column(db_enum(AspectType, 15), nullable=False)
    exact_angle: Mapped[float] = mapped_column(Float, nullable=False)
    orb: Mapped[float] = mapped_column(Float, nullable=False)

    natal_chart: Mapped["NatalChart"] = relationship(back_populates="aspects")
