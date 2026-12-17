import uuid
from typing import TYPE_CHECKING, Any
from sqlalchemy import DateTime, ForeignKey, Index, JSON, Numeric, String, UniqueConstraint, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship
from pgvector.sqlalchemy import Vector
from app.models.base import Base, JSONBType, TimestampMixin, UUIDPrimaryKeyMixin

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.job import Job


class UserEmbedding(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    384-dimensional dense semantic profile vector for a candidate.
    """
    __tablename__ = "user_embeddings"

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    embedding: Mapped[list[float]] = mapped_column(
        Vector(384).with_variant(JSON(), "sqlite"), nullable=False
    )
    model_name: Mapped[str] = mapped_column(String(100), default="all-MiniLM-L6-v2", nullable=False)


class JobMatch(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """
    Calculated 6-factor hybrid match between a candidate and a discovered job.
    """
    __tablename__ = "job_matches"
    __table_args__ = (
        UniqueConstraint("user_id", "job_id", name="uq_user_job_match"),
        Index("idx_job_matches_user_score", "user_id", "overall_score"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    job_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    overall_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    skill_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    semantic_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    experience_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    location_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    preference_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    freshness_score: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    matched_skills: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    missing_skills: Mapped[list[str]] = mapped_column(JSONBType, default=list, nullable=False)
    explanation: Mapped[dict[str, Any]] = mapped_column(JSONBType, default=dict, nullable=False)
    status: Mapped[str] = mapped_column(String(50), default="unseen", nullable=False)  # unseen, viewed, dismissed, saved

    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="matches")
    job: Mapped["Job"] = relationship("Job", back_populates="matches")
