from enum import Enum
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field
from typing import Literal, TypedDict

class InvestigationStatus(str, Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    
class InvestigationCreate(BaseModel):
    incident_id: UUID
    
class StructuredEvidence(BaseModel):
    evidence_id: str
    source_type: Literal["log", "metric", "deployment"]
    observation: str
    observed_at: datetime
    service_name: str
    incident_id: str
    
class InvestigationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    incident_id: UUID
    status: InvestigationStatus
    findings: str | None
    root_cause: str | None
    created_at: datetime
    completed_at: datetime | None
    
class InvestigationUpdate(BaseModel):
    status: InvestigationStatus
    findings: str | None = None
    root_cause: str | None = None
    

class RelatedDeployment(BaseModel):
    deployment_id: UUID
    version: str
    environment: str
    status: str
    deployed_at: datetime

class IncidentLogAnalysisResponse(BaseModel):
    total_logs: int
    incident_id: UUID
    error_count: int
    error_rate: float
    latest_error: str | None
    error_counts_by_service: dict[str, int]
    warning_count: int
    warning_counts_by_service: dict[str, int]
    latest_warning: str | None
    severity_distribution: dict[str, int]
    service_health: dict[str, dict[str, str | int]]
    log_summary: str
    has_critical_logs: bool
    risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    recommendation: str
    analysis_timestamp: datetime
    log_volume: Literal["LOW", "MEDIUM", "HIGH"]
    has_recent_deployment: bool
    related_deployments: list[RelatedDeployment]
    deployment_finding: str
    

class EvidenceFinding(BaseModel):
    source: Literal["LOGS", "METRICS", "DEPLOYMENTS"]
    severity: Literal["LOW", "MEDIUM", "HIGH"]
    description: str


class UnifiedIncidentAnalysisResponse(BaseModel):
    incident_id: UUID
    overall_health: Literal[
        "HEALTHY", "DEGRADED", "CRITICAL", "UNKNOWN"
    ]
    overall_risk_level: Literal["LOW", "MEDIUM", "HIGH"]

    log_risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    metric_risk_level: Literal["LOW", "MEDIUM", "HIGH"]
    has_recent_deployment: bool

    findings: list[EvidenceFinding]
    recommendation: str
    analysis_timestamp: datetime

class IncidentTimelineEvent(BaseModel):
    source: Literal["LOGS", "METRICS", "DEPLOYMENTS"]
    timestamp: datetime
    service_name: str
    severity: Literal["INFO", "WARNING", "ERROR", "CRITICAL"]
    description: str


class IncidentTimelineResponse(BaseModel):
    incident_id: UUID
    total_events: int
    events: list[IncidentTimelineEvent]
    analysis_timestamp: datetime
    
class RootCauseHypothesis(BaseModel):
    title: str
    description: str
    confidence_score: float
    supporting_evidence: list[str]
    contradicting_evidence: list[str]

class HypothesisEvidenceEvaluation(BaseModel):
    relevance_score: float = Field(ge=0.0, le=1.0)
    support_score: float = Field(ge=0.0, le=1.0)
    contradiction_score: float = Field(ge=0.0, le=1.0)

    supporting_evidence: list[str]
    contradicting_evidence: list[str]
    missing_evidence: list[str]

    evaluation_summary: str

class RootCauseAnalysisResponse(BaseModel):
    incident_id: UUID
    most_likely_cause: str
    confidence_score: float
    hypotheses: list[RootCauseHypothesis]
    evidence_summary: list[str]
    analysis_timestamp: datetime


class EvidenceQualityAssessment(BaseModel):
    completeness_score: float = Field(ge=0.0, le=1.0)
    freshness_score: float = Field(ge=0.0, le=1.0)
    relevance_score: float = Field(ge=0.0, le=1.0)
    quality_score: float = Field(ge=0.0, le=1.0)

    conflict_detected: bool
    limitations: list[str]
    assessment_summary: str

class InvestigationGraphState(TypedDict):
    incident_id: str
    incident_created_at: datetime | None
    log_findings: list[str]
    metric_findings: list[str]
    deployment_findings: list[str]

    log_evidence: list[dict]
    metric_evidence: list[dict]
    deployment_evidence: list[dict]
    structured_evidence: list[dict]

    evidence_quality: dict
    root_cause_hypotheses: list[dict]
    investigation_summary: str
    analysis_source: Literal["llm", "deterministic_fallback"]
    
class LLMRootCauseHypothesis(BaseModel):
    title: str
    description: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    supporting_evidence: list[str]
    contradicting_evidence: list[str]


class LLMRootCauseAnalysis(BaseModel):
    most_likely_cause: str
    confidence_score: float = Field(ge=0.0, le=1.0)
    hypotheses: list[LLMRootCauseHypothesis]
    evidence_summary: list[str]
    reasoning: str

class ConfidenceExplanation(BaseModel):
    original_confidence: float = Field(ge=0.0, le=1.0)
    quality_penalty: float = Field(ge=0.0, le=1.0)
    contradiction_penalty: float = Field(ge=0.0, le=1.0)
    final_confidence: float = Field(ge=0.0, le=1.0)
    explanation: str

class HypothesisExplainability(BaseModel):
    evidence_evaluation: HypothesisEvidenceEvaluation
    confidence_explanation: ConfidenceExplanation

class ExplainableRootCauseHypothesis(BaseModel):
    title: str
    description: str | None = None

    confidence_score: float = Field(ge=0.0, le=1.0)

    supporting_evidence: list[str]
    contradicting_evidence: list[str]

    evidence_evaluation: HypothesisEvidenceEvaluation

    original_confidence_score: float = Field(
        ge=0.0,
        le=1.0,
    )
    confidence_adjustment: float

    quality_penalty: float = Field(ge=0.0, le=1.0)
    contradiction_penalty: float = Field(ge=0.0, le=1.0)

    confidence_explanation: ConfidenceExplanation


class MultiAgentInvestigationResponse(BaseModel):
    incident_id: UUID
    incident_created_at: datetime | None = None

    log_findings: list[str]
    metric_findings: list[str]
    deployment_findings: list[str]

    log_evidence: list[dict]
    metric_evidence: list[dict]
    deployment_evidence: list[dict]
    structured_evidence: list[dict]

    evidence_quality: EvidenceQualityAssessment

    root_cause_hypotheses: list[
        ExplainableRootCauseHypothesis
    ]

    investigation_summary: str

    analysis_source: Literal[
        "llm",
        "deterministic_fallback",
    ]
    
class RemediationRecommendation(BaseModel):
    action: str
    category: Literal[
        "infrastructure",
        "application",
        "deployment",
        "general",
    ]
    priority: Literal["LOW", "MEDIUM", "HIGH"]

    rationale: str

    supporting_evidence: list[str]
    limitations: list[str]

    requires_approval: bool = True


class HypothesisRemediation(BaseModel):
    hypothesis_title: str

    confidence_score: float = Field(
        ge=0.0,
        le=1.0,
    )

    recommendations: list[RemediationRecommendation]


class RemediationAnalysisResponse(BaseModel):
    incident_id: UUID

    recommendations: list[HypothesisRemediation]

    analysis_summary: str