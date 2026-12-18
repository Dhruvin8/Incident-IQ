
from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DeploymentStatus(str, Enum):
    SUCCESS = "SUCCESS"
    FAILED = "FAILED"
    ROLLED_BACK = "ROLLED_BACK"


class DeploymentCreate(BaseModel):
    service_name: str = Field(min_length=2, max_length=100)
    version: str = Field(min_length=1, max_length=50)
    environment: str = Field(min_length=2, max_length=50)
    status: DeploymentStatus


class DeploymentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    service_name: str
    version: str
    environment: str
    status: DeploymentStatus
    deployed_at: datetime
