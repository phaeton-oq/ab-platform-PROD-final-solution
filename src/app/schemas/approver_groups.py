from __future__ import annotations

from pydantic import BaseModel, Field


class ApproverGroupUpsertRequest(BaseModel):
    min_approvals: int = Field(ge=1)
    approver_ids: list[str] = Field(default_factory=list)


class ApproverGroupPolicyResponse(BaseModel):
    experimenter_id: str
    min_approvals: int
    approver_ids: list[str]
    effective_approver_ids: list[str]
    fallback_policy: bool
