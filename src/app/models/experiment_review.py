from __future__ import annotations

from sqlalchemy import Enum, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, ReviewDecision, TimestampMixin, generate_uuid


class ExperimentReview(Base, TimestampMixin):
    __tablename__ = "experiment_reviews"
    __table_args__ = (
        UniqueConstraint(
            "experiment_id",
            "reviewer_id",
            "review_round",
            name="uq_experiment_reviewer_round",
        ),
    )

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    experiment_id: Mapped[str] = mapped_column(ForeignKey("experiments.id"), index=True)
    reviewer_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    decision: Mapped[ReviewDecision] = mapped_column(Enum(ReviewDecision), nullable=False)
    comment: Mapped[str] = mapped_column(String(1000), default="")
    review_round: Mapped[int] = mapped_column(Integer, default=1)
