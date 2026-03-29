from __future__ import annotations

from sqlalchemy import JSON, Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, FlagValueType, TimestampMixin, generate_uuid


class FeatureFlag(Base, TimestampMixin):
    __tablename__ = "feature_flags"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    key: Mapped[str] = mapped_column(String(128), unique=True, index=True)
    value_type: Mapped[FlagValueType] = mapped_column(Enum(FlagValueType), nullable=False)
    default_value: Mapped[object] = mapped_column(JSON, nullable=False)
    description: Mapped[str | None] = mapped_column(String(500), nullable=True)
