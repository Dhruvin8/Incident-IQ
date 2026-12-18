
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.schemas.investigation import (
    EvidenceFinding,
    UnifiedIncidentAnalysisResponse,
)
from app.services.investigation_service import analyze_incident_logs
from app.services.metric_analysis_service import analyze_incident_metrics


def analyze_incident(
    db: Session,
    incident_id: UUID,
) -> UnifiedIncidentAnalysisResponse:

    log_analysis = analyze_incident_logs(db, incident_id)
    metric_analysis = analyze_incident_metrics(db, incident_id)

    log_risk = log_analysis["risk_level"]
    metric_risk = metric_analysis.overall_risk_level

    risk_priority = {
        "LOW": 1,
        "MEDIUM": 2,
        "HIGH": 3,
    }

    overall_risk = max(
        [log_risk, metric_risk],
        key=lambda risk: risk_priority[risk],
    )

    health_priority = {
        "UNKNOWN": 0,
        "HEALTHY": 1,
        "DEGRADED": 2,
        "CRITICAL": 3,
    }

    overall_health = max(
        [
            metric_analysis.overall_health,
            (
                "CRITICAL"
                if log_risk == "HIGH"
                else "DEGRADED"
                if log_risk == "MEDIUM"
                else "HEALTHY"
            ),
        ],
        key=lambda health: health_priority[health],
    )

    findings = []

    if log_risk != "LOW":
        findings.append(
            EvidenceFinding(
                source="LOGS",
                severity=log_risk,
                description=log_analysis["recommendation"],
            )
        )

    for service_name, service in metric_analysis.service_health.items():
        for finding in service.findings:
            if " is critical:" in finding:
                severity = "HIGH"
            elif " is degraded:" in finding:
                severity = "MEDIUM"
            else:
                severity = "LOW"

            findings.append(
                EvidenceFinding(
                    source="METRICS",
                    severity=severity,
                    description=f"{service_name}: {finding}",
                )
            )
            
    if log_analysis["has_recent_deployment"]:
        findings.append(
            EvidenceFinding(
                source="DEPLOYMENTS",
                severity="LOW",
                description=log_analysis["deployment_finding"],
            )
        )

    recommendations = {
        "HIGH": (
            "Immediately investigate critical logs and infrastructure "
            "conditions. Review recent deployments before selecting "
            "a remediation action."
        ),
        "MEDIUM": (
            "Investigate degraded logs and infrastructure metrics. "
            "Monitor affected services and review deployment history."
        ),
        "LOW": (
            "No significant risk detected in the available evidence. "
            "Continue monitoring the affected services."
        ),
    }

    return UnifiedIncidentAnalysisResponse(
        incident_id=incident_id,
        overall_health=overall_health,
        overall_risk_level=overall_risk,
        log_risk_level=log_risk,
        metric_risk_level=metric_risk,
        has_recent_deployment=log_analysis["has_recent_deployment"],
        findings=findings,
        recommendation=recommendations[overall_risk],
        analysis_timestamp=datetime.now(timezone.utc),
    )
