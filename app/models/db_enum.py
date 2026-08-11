"""A `str`-Enum-backed SQLAlchemy column type.

Plain `String` columns typed `Mapped[SomeEnum]` are a trap: SQLAlchemy only
uses that annotation for static typing, so values round-trip through the DB
as *plain strings*, not enum members — code that does `model.field.value`
works right after assignment but breaks the moment the row is reloaded
(e.g. after `db.refresh()`). `sa.Enum(..., native_enum=False)` fixes this
at the type level: SQLAlchemy converts to/from the enum on every read and
write. `native_enum=False` stores it as a plain VARCHAR (portable between
SQLite tests and Postgres, and never requires an `ALTER TYPE ... ADD VALUE`
migration when a new enum member is added).
"""

from enum import Enum

from sqlalchemy import Enum as SAEnum


def db_enum(enum_cls: type[Enum], length: int) -> SAEnum:
    return SAEnum(
        enum_cls,
        values_callable=lambda obj: [member.value for member in obj],
        native_enum=False,
        length=length,
    )
