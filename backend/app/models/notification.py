import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any
from sqlalchemy import DateTime, ForeignKey, Index, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, JSONBType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.job import Job


class Notification(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Candidate notification log and dispatch state.
    """
    __tablename__ = "notifications"
    __table_args__ = (
        Index("idx_notifications_user_status", "user_id", "status", "created_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("jobs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    type: Mapped[str] = mapped_column(
        String(50), nullable=False
    )  # instant_match, daily_digest, application_update, system
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    priority: Mapped[str] = mapped_column(
        String(20), default="normal", nullable=False
    )  # critical, high, normal, low
    status: Mapped[str] = mapped_column(
        String(50), default="pending", nullable=False
    )  # pending, sent, delivered, failed, read
    payload: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    read_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="notifications")
    job: Mapped["Job | None"] = relationship("Job", back_populates="notifications")
