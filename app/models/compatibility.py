from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String, Text, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.db_enum import db_enum
from app.models.enums import AspectType, CelestialBody, Language, PersonalizationConfidence
from app.models.mixins import UUIDPrimaryKeyMixin


class CompatibilityReport(UUIDPrimaryKeyMixin, Base):
    """A Premium synastry result for (user, partner). Recomputed in place
    (same row) if the user regenerates it — never duplicated per request.
    """

    __tablename__ = "compatibility_reports"
    __table_args__ = (
        UniqueConstraint("user_id", "partner_id", "language", name="uq_compatibility_slot"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    partner_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("partners.id", ondelete="CASCADE"), nullable=False
    )
    language: Mapped[Language] = mapped_column(db_enum(Language, 2), nullable=False)

    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    love_score: Mapped[int] = mapped_column(Integer, nullable=False)
    emotional_score: Mapped[int] = mapped_column(Integer, nullable=False)
    communication_score: Mapped[int] = mapped_column(Integer, nullable=False)
    sexual_chemistry_score: Mapped[int] = mapped_column(Integer, nullable=False)
    long_term_score: Mapped[int] = mapped_column(Integer, nullable=False)

    strengths: Mapped[list] = mapped_column(JSON, nullable=False)
    challenges: Mapped[list] = mapped_column(JSON, nullable=False)
    advice: Mapped[str] = mapped_column(Text, nullable=False)

    confidence: Mapped[PersonalizationConfidence] = mapped_column(db_enum(PersonalizationConfidence, 10), nullable=False)
    ai_provider: Mapped[str] = mapped_column(String(30), nullable=False)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    partner: Mapped["Partner"] = relationship(back_populates="compatibility_reports")
    synastry_aspects: Mapped[list["SynastryAspect"]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )


class SynastryAspect(UUIDPrimaryKeyMixin, Base):
    """One cross-chart aspect (user's body vs. partner's body) behind a
    CompatibilityReport — the real astrology data the AI's `strengths` /
    `challenges` / `advice` text must be grounded in.
    """

    __tablename__ = "synastry_aspects"

    report_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("compatibility_reports.id", ondelete="CASCADE"), nullable=False
    )
    user_body: Mapped[CelestialBody] = mapped_column(db_enum(CelestialBody, 10), nullable=False)
    partner_body: Mapped[CelestialBody] = mapped_column(db_enum(CelestialBody, 10), nullable=False)
    aspect_type: Mapped[AspectType] = mapped_column(db_enum(AspectType, 15), nullable=False)
    orb: Mapped[float] = mapped_column(Float, nullable=False)

    report: Mapped["CompatibilityReport"] = relationship(back_populates="synastry_aspects")
