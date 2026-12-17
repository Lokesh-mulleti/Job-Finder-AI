import uuid
from datetime import datetime, timezone
from typing import Any
from sqlalchemy import DateTime, JSON, Uuid
from sqlalchemy.dialects import postgresql
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column
from sqlalchemy.types import TypeDecorator

# Universal JSON type that uses PostgreSQL JSONB in production and JSON in SQLite
JSONBType = JSON().with_variant(postgresql.JSONB(), "postgresql")


class Base(DeclarativeBase):
    """
    Base Declarative class for all SQLAlchemy 2.0 models.
    """
    pass


class TimestampMixin:
    """
    Mixin providing standard created_at and updated_at UTC timestamps.
    """
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )


class UUIDPrimaryKeyMixin:
    """
    Mixin providing a UUID v4 primary key compatible with both PostgreSQL and SQLite.
    """
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
        nullable=False,
    )
