import uuid
from typing import TYPE_CHECKING
from sqlalchemy import Boolean, ForeignKey, Numeric, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import Base, JSONBType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User


class JobPreference(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    User search preferences, salary boundaries, and matching thresholds.
    """
    __tablename__ = "job_preferences"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    minimum_match_score: Mapped[float] = mapped_column(
        Numeric(5, 2), default=75.00, nullable=False
    )
    instant_alert_threshold: Mapped[float] = mapped_column(
        Numeric(5, 2), default=90.00, nullable=False
    )
    preferred_locations: Mapped[list[str]] = mapped_column(
        JSONBType, default=list, nullable=False
    )
    preferred_roles: Mapped[list[str]] = mapped_column(
        JSONBType, default=list, nullable=False
    )
    remote_preference: Mapped[str] = mapped_column(
        String(50), default="any", nullable=False
    )  # remote_only, hybrid, onsite, any
    employment_types: Mapped[list[str]] = mapped_column(
        JSONBType, default=lambda: ["Full-time"], nullable=False
    )
    minimum_salary: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    maximum_salary: Mapped[float | None] = mapped_column(Numeric(12, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    experience_levels: Mapped[list[str]] = mapped_column(
        JSONBType, default=list, nullable=False
    )
    notification_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )
    daily_digest_enabled: Mapped[bool] = mapped_column(
        Boolean, default=True, nullable=False
    )

    # Relationship
    user: Mapped["User"] = relationship("User", back_populates="preferences")

    def __repr__(self) -> str:
        return f"<JobPreference user_id={self.user_id} min_score={self.minimum_match_score}>"
