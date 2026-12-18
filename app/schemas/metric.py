
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field
from app.schemas.investigation import StructuredEvidence
from typing import Literal

class MetricCreate(BaseModel):
    service_name: str = Field(min_length=2, max_length=100)
    metric_name: str = Field(min_length=2, max_length=50)
    metric_value: float = Field(ge=0)
    unit: str = Field(min_length=1, max_length=20)
    incident_id: UUID | None = None


class MetricResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    service_name: str
    metric_name: str
    metric_value: float
    unit: str
    timestamp: datetime
    incident_id: UUID | None
class MetricHealthResponse(BaseModel):
    service_name: str
    cpu_usage: float | None
    memory_usage: float | None
    request_latency: float | None
    error_rate: float | None
    db_connection_usage: float | None

    health: Literal["HEALTHY", "DEGRADED", "CRITICAL", "UNKNOWN",]
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    risk_score: int

    findings: list[str]
    recommendation: str


class IncidentMetricAnalysisResponse(BaseModel):
    incident_id: UUID
    total_metrics: int
    services_analyzed: int
    service_health: dict[str, MetricHealthResponse]
    structured_evidence: list[StructuredEvidence] = Field(default_factory=list)
    overall_health: Literal["HEALTHY", "DEGRADED", "CRITICAL", "UNKNOWN"]
    overall_risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    recommendation: str
    analysis_timestamp: datetime
