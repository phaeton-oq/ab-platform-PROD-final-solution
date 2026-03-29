from __future__ import annotations

from app.core.errors import ForbiddenError, NotFoundError, ValidationFailure
from app.models.base import Role
from app.repositories.approvers_repo import ApproversRepo
from app.repositories.users_repo import UsersRepo


class ReviewService:
    @staticmethod
    def approval_policy(db, *, owner_id: str) -> tuple[set[str], int]:
        group = ApproversRepo.get_group_for_experimenter(db, owner_id)
        admin_ids = set(UsersRepo.list_admin_ids(db))

        if group is None:
            return admin_ids, 1

        members = set(ApproversRepo.list_group_members(db, group.id))
        if not members:
            return admin_ids, 1

        return members | admin_ids, max(1, int(group.min_approvals))

    @staticmethod
    def ensure_reviewer_allowed(db, *, owner_id: str, reviewer_id: str, reviewer_role: Role) -> int:
        allowed_ids, min_approvals = ReviewService.approval_policy(db, owner_id=owner_id)

        if reviewer_role == Role.ADMIN:
            return min_approvals

        if reviewer_id not in allowed_ids:
            raise ForbiddenError("reviewer is not allowed for experiment owner")

        return min_approvals

    @staticmethod
    def set_approval_policy(
        db,
        *,
        experimenter_id: str,
        min_approvals: int,
        approver_ids: list[str],
    ) -> None:
        experimenter = UsersRepo.get(db, experimenter_id)
        if experimenter is None:
            raise NotFoundError(
                "experimenter not found", details={"experimenter_id": experimenter_id}
            )
        if experimenter.role != Role.EXPERIMENTER:
            raise ValidationFailure("target user must have experimenter role")

        unique_approver_ids = list(dict.fromkeys(approver_ids))
        if min_approvals < 1:
            raise ValidationFailure("min_approvals must be >= 1")
        if len(unique_approver_ids) < min_approvals:
            raise ValidationFailure(
                "approver_ids count must be >= min_approvals",
                details={
                    "min_approvals": min_approvals,
                    "approver_count": len(unique_approver_ids),
                },
            )

        for approver_id in unique_approver_ids:
            user = UsersRepo.get(db, approver_id)
            if user is None:
                raise NotFoundError("approver user not found", details={"approver_id": approver_id})
            if not user.is_active:
                raise ValidationFailure(
                    "approver user is inactive", details={"approver_id": approver_id}
                )
            if user.role not in {Role.APPROVER, Role.ADMIN}:
                raise ValidationFailure(
                    "approver user must have approver/admin role",
                    details={"approver_id": approver_id, "role": user.role},
                )

        ApproversRepo.set_group(
            db,
            experimenter_id=experimenter_id,
            min_approvals=min_approvals,
            approver_ids=unique_approver_ids,
        )

    @staticmethod
    def get_policy_details(db, *, experimenter_id: str) -> dict:
        experimenter = UsersRepo.get(db, experimenter_id)
        if experimenter is None:
            raise NotFoundError(
                "experimenter not found", details={"experimenter_id": experimenter_id}
            )
        if experimenter.role != Role.EXPERIMENTER:
            raise ValidationFailure("target user must have experimenter role")

        group = ApproversRepo.get_group_for_experimenter(db, experimenter_id)
        if group is None:
            admin_ids = sorted(UsersRepo.list_admin_ids(db))
            return {
                "experimenter_id": experimenter_id,
                "min_approvals": 1,
                "approver_ids": [],
                "effective_approver_ids": admin_ids,
                "fallback_policy": True,
            }

        group_approver_ids = sorted(ApproversRepo.list_group_members(db, group.id))
        effective_ids, threshold = ReviewService.approval_policy(db, owner_id=experimenter_id)
        return {
            "experimenter_id": experimenter_id,
            "min_approvals": threshold,
            "approver_ids": group_approver_ids,
            "effective_approver_ids": sorted(effective_ids),
            "fallback_policy": len(group_approver_ids) == 0,
        }
