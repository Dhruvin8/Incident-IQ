
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel
class DeploymentCorrelationResponse(BaseModel):
    incident_id: UUID
    service_name: str
    incident_created_at: datetime
    related_deployments: list[dict]
    has_recent_deployment: bool
    deployment_event_count: int
    distinct_version_count: int
    finding: str
