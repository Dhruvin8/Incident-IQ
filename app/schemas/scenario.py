from enum import Enum
from uuid import UUID

from pydantic import BaseModel


class ScenarioType(str, Enum):
    PAYMENT_FAILURE_AFTER_DEPLOYMENT = "PAYMENT_FAILURE_AFTER_DEPLOYMENT"


class ScenarioCreate(BaseModel):
    scenario: ScenarioType


class ScenarioResponse(BaseModel):
    scenario: ScenarioType
    incident_id: UUID
    deployment_id: UUID
    logs_created: int
    metrics_created: int
    deployments_created: int
    message: str