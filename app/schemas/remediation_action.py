from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


ActionStatus = Literal[
    "PENDING_APPROVAL", "APPROVED", "REJECTED", "IN_PROGRESS",
    "SUCCEEDED", "FAILED", "INCONCLUSIVE",
]


class RemediationActionCreate(BaseModel):
    incident_id: UUID
    hypothesis_title: str = Field(min_length=3, max_length=250)
    action: str = Field(min_length=5)
    category: Literal["infrastructure", "application", "deployment", "general"]
    priority: Literal["LOW", "MEDIUM", "HIGH"]
    rationale: str = Field(min_length=3)
    supporting_evidence: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)
    requested_by: str | None = Field(default=None, max_length=120)


class RemediationActionUpdate(BaseModel):
    status: ActionStatus
    approved_by: str | None = Field(default=None, max_length=120)
    outcome: str | None = None
    before_metrics: dict[str, float] | None = None
    after_metrics: dict[str, float] | None = None

    @model_validator(mode="after")
    def validate_transition_payload(self):
        if self.status == "APPROVED" and not self.approved_by:
            raise ValueError("approved_by is required when approving an action")
        if self.status in {"SUCCEEDED", "FAILED", "INCONCLUSIVE"} and not self.outcome:
            raise ValueError("outcome is required when completing an action")
        return self


class RemediationActionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    incident_id: UUID
    hypothesis_title: str
    action: str
    category: str
    priority: str
    rationale: str
    supporting_evidence: list[str]
    limitations: list[str]
    status: str
    requested_by: str | None
    approved_by: str | None
    outcome: str | None
    before_metrics: dict[str, float]
    after_metrics: dict[str, float]
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None


class RemediationOutcomeSummary(BaseModel):
    total_actions: int
    pending_approval: int
    approved: int
    in_progress: int
    succeeded: int
    failed: int
    inconclusive: int
    rejected: int
    completed_actions: int
    success_rate: float
    by_category: dict[str, dict[str, int]]
    note: str
