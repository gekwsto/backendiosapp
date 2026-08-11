from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin
from app.db.base import Base
from app.models.db_enum import db_enum
from app.models.enums import SubscriptionStatus


class Subscription(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Premium entitlement abstraction. No real payment processing here —
    `source` records where a row came from ("dev_manual" today,
    "app_store" once StoreKit server notifications are wired up) so the
    real integration is additive, not a rewrite. `is_premium` reads the
    most recent row per user; see SubscriptionService.
    """

    __tablename__ = "subscriptions"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    product_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    status: Mapped[SubscriptionStatus] = mapped_column(db_enum(SubscriptionStatus, 20), nullable=False)
    source: Mapped[str] = mapped_column(String(30), default="dev_manual", nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    user: Mapped["User"] = relationship(back_populates="subscriptions")
