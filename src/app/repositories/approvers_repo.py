from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.approver_group import ApproverGroup, ApproverGroupMember


class ApproversRepo:
    @staticmethod
    def get_group_for_experimenter(db: Session, experimenter_id: str) -> ApproverGroup | None:
        stmt = select(ApproverGroup).where(ApproverGroup.experimenter_id == experimenter_id)
        return db.scalar(stmt)

    @staticmethod
    def list_group_members(db: Session, group_id: str) -> list[str]:
        stmt = select(ApproverGroupMember.approver_id).where(
            ApproverGroupMember.group_id == group_id
        )
        return list(db.scalars(stmt))

    @staticmethod
    def set_group(
        db: Session,
        *,
        experimenter_id: str,
        min_approvals: int,
        approver_ids: list[str],
    ) -> ApproverGroup:
        group = ApproversRepo.get_group_for_experimenter(db, experimenter_id)
        if group is None:
            group = ApproverGroup(experimenter_id=experimenter_id, min_approvals=min_approvals)
            db.add(group)
            db.flush()
        else:
            group.min_approvals = min_approvals
            db.flush()

        db.execute(delete(ApproverGroupMember).where(ApproverGroupMember.group_id == group.id))
        for approver_id in approver_ids:
            db.add(ApproverGroupMember(group_id=group.id, approver_id=approver_id))

        db.flush()
        return group
