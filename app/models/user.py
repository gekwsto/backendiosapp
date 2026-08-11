from __future__ import annotations

import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base
from app.models.db_enum import db_enum
from app.models.enums import Language
from app.models.mixins import TimestampMixin, UUIDPrimaryKeyMixin


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """An AstroMe account.

    Identity is deliberately abstracted behind two nullable, independently
    unique columns rather than one hardcoded provider: `dev_identifier` for
    the bearer-token dev auth used before the app ships, `apple_user_id` for
    Sign in with Apple once it's wired up. Exactly one of them is expected
    to be set per user; nothing downstream (birth profile, forecasts,
    subscription) needs to know which.
    """

    __tablename__ = "users"

    dev_identifier: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    apple_user_id: Mapped[str | None] = mapped_column(String(255), unique=True, nullable=True)
    email: Mapped[str | None] = mapped_column(String(320), nullable=True)
    locale: Mapped[Language] = mapped_column(db_enum(Language, 2), default=Language.el, nullable=False)

    birth_profile: Mapped["BirthProfile | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    natal_chart: Mapped["NatalChart | None"] = relationship(
        back_populates="user", uselist=False, cascade="all, delete-orphan"
    )
    partners: Mapped[list["Partner"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    subscriptions: Mapped[list["Subscription"]] = relationship(
        back_populates="user", cascade="all, delete-orphan", order_by="Subscription.created_at.desc()"
    )
