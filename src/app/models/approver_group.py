from __future__ import annotations

from sqlalchemy import ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, generate_uuid


class ApproverGroup(Base, TimestampMixin):
    __tablename__ = "approver_groups"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=generate_uuid)
    experimenter_id: Mapped[str] = mapped_column(ForeignKey("users.id"), unique=True)
    min_approvals: Mapped[int] = mapped_column(Integer, default=1)


class ApproverGroupMember(Base):
    __tablename__ = "approver_group_members"
    __table_args__ = (UniqueConstraint("group_id", "approver_id", name="uq_group_approver"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    group_id: Mapped[str] = mapped_column(ForeignKey("approver_groups.id"))
    approver_id: Mapped[str] = mapped_column(ForeignKey("users.id"))
