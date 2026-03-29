from __future__ import annotations

from fastapi import APIRouter, Depends

from app.api.deps import get_db_dep, require_roles
from app.models.base import Role
from app.schemas.approver_groups import ApproverGroupPolicyResponse, ApproverGroupUpsertRequest
from app.services.review_service import ReviewService

router = APIRouter(prefix="/api/v1/approver-groups", tags=["approver_groups"])


@router.get("/{experimenter_id}", response_model=ApproverGroupPolicyResponse)
def get_approver_group_policy(
    experimenter_id: str,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN)),
):
    return ApproverGroupPolicyResponse(
        **ReviewService.get_policy_details(db, experimenter_id=experimenter_id)
    )


@router.put("/{experimenter_id}", response_model=ApproverGroupPolicyResponse)
def put_approver_group_policy(
    experimenter_id: str,
    payload: ApproverGroupUpsertRequest,
    db=Depends(get_db_dep),
    _=Depends(require_roles(Role.ADMIN)),
):
    ReviewService.set_approval_policy(
        db,
        experimenter_id=experimenter_id,
        min_approvals=payload.min_approvals,
        approver_ids=payload.approver_ids,
    )
    db.commit()
    return ApproverGroupPolicyResponse(
        **ReviewService.get_policy_details(db, experimenter_id=experimenter_id)
    )
