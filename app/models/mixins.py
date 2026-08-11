import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column


class UUIDPrimaryKeyMixin:
    # sqlalchemy.Uuid is dialect-portable: native UUID on Postgres
    # (production), CHAR(32) on SQLite (tests) — no per-backend branching
    # needed anywhere models are used.
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4
    )


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class TimestampMixin:
    # Python-side `default` (microsecond precision, used by every ORM
    # insert) alongside `server_default` (a safety net for non-ORM
    # inserts). Relying on server_default alone is a trap on SQLite, whose
    # CURRENT_TIMESTAMP only has *second* resolution — two rows inserted in
    # the same second (e.g. Subscription history rows in a test) would get
    # identical timestamps and make "most recent" ordering ambiguous.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_utcnow,
        server_default=func.now(),
        onupdate=_utcnow,
        nullable=False,
    )
