
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.schemas.investigation import (
    RootCauseAnalysisResponse,
    RootCauseHypothesis,
)
from app.services.investigation_service import analyze_incident_logs
from app.services.metric_analysis_service import analyze_incident_metrics


def analyze_root_cause(
    db: Session,
    incident_id: UUID,
) -> RootCauseAnalysisResponse:

    log_analysis = analyze_incident_logs(db, incident_id)
    metric_analysis = analyze_incident_metrics(db, incident_id)

    hypotheses = []
    evidence_summary = []

    log_risk = log_analysis["risk_level"]

    if log_risk != "LOW":
        evidence_summary.append(
            f"Log analysis identified {log_risk} risk."
        )

    if log_analysis["has_critical_logs"]:
        evidence_summary.append(
            "Critical log entries were detected."
        )

    if log_analysis["has_recent_deployment"]:
        evidence_summary.append(
            log_analysis["deployment_finding"]
        )

    for service_name, service in metric_analysis.service_health.items():
        for finding in service.findings:
            evidence_summary.append(
                f"{service_name}: {finding}"
            )

    # Hypothesis 1: Deployment-related regression
    if log_analysis["has_recent_deployment"]:
        supporting = [
            log_analysis["deployment_finding"]
        ]

        if log_risk in ("HIGH", "MEDIUM"):
            supporting.append(
                "Elevated log risk was detected during the incident."
            )

        deployment_confidence = (
            0.75 if log_risk == "HIGH" else
            0.60 if log_risk == "MEDIUM" else
            0.35
        )

        hypotheses.append(
            RootCauseHypothesis(
                title="Possible deployment-related regression",
                description=(
                    "A production deployment occurred before the incident. "
                    "It may have introduced a regression, but temporal "
                    "correlation alone does not establish causation."
                ),
                confidence_score=deployment_confidence,
                supporting_evidence=supporting,
                contradicting_evidence=[],
            )
        )

    # Hypothesis 2: Infrastructure resource pressure
    infrastructure_findings = [
        finding
        for service in metric_analysis.service_health.values()
        for finding in service.findings
        if " is critical:" in finding or " is degraded:" in finding
    ]

    if infrastructure_findings:
        critical_metrics = [
            finding
            for finding in infrastructure_findings
            if " is critical:" in finding
        ]

        infrastructure_confidence = (
            0.80 if critical_metrics else 0.65
        )

        hypotheses.append(
            RootCauseHypothesis(
                title="Infrastructure resource pressure",
                description=(
                    "Infrastructure metrics indicate degraded or critical "
                    "resource conditions that may have contributed to "
                    "the incident."
                ),
                confidence_score=infrastructure_confidence,
                supporting_evidence=infrastructure_findings,
                contradicting_evidence=[],
            )
        )

    # Hypothesis 3: Application or dependency failure
    if log_risk in ("HIGH", "MEDIUM"):
        hypotheses.append(
            RootCauseHypothesis(
                title="Application or dependency failure",
                description=(
                    "Elevated application log severity suggests a possible "
                    "application failure or downstream dependency issue."
                ),
                confidence_score=(
                    0.70 if log_risk == "HIGH" else 0.55
                ),
                supporting_evidence=[
                    log_analysis["recommendation"]
                ],
                contradicting_evidence=[],
            )
        )

    hypotheses.sort(
        key=lambda hypothesis: hypothesis.confidence_score,
        reverse=True,
    )

    if hypotheses:
        most_likely = hypotheses[0]
        most_likely_cause = most_likely.title
        confidence_score = most_likely.confidence_score
    else:
        most_likely_cause = (
            "Insufficient evidence to identify a likely root cause."
        )
        confidence_score = 0.0

    return RootCauseAnalysisResponse(
        incident_id=incident_id,
        most_likely_cause=most_likely_cause,
        confidence_score=confidence_score,
        hypotheses=hypotheses,
        evidence_summary=evidence_summary,
        analysis_timestamp=datetime.now(timezone.utc),
    )
