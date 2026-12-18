from uuid import UUID
from pydantic import BaseModel, Field


class InvestigationEvaluationResponse(BaseModel):
    incident_id: UUID
    hypothesis_count: int
    evidence_coverage: float = Field(ge=0.0, le=1.0)
    grounding_ratio: float = Field(ge=0.0, le=1.0)
    contradiction_awareness: float = Field(ge=0.0, le=1.0)
    average_confidence: float = Field(ge=0.0, le=1.0)
    high_confidence_with_contradictions: int
    evaluation_notes: list[str]
    evaluation_scope: str


class IncidentAnalysisReportResponse(BaseModel):
    incident_id: UUID
    investigation: dict
    remediation: dict
    evaluation: InvestigationEvaluationResponse
