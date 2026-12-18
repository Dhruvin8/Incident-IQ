
from datetime import datetime, timezone
from uuid import UUID

from app.models.log import Log
from app.models.incident import Incident

from sqlalchemy.orm import Session

from app.models.investigation import Investigation
from app.schemas.investigation import (
    InvestigationCreate,
    InvestigationStatus,
    InvestigationUpdate,
)

from app.services.deployment_correlation_service import (
    correlate_incident_deployments,
)

from app.schemas.log import LogLevel


def create_investigation(
    db: Session,
    data: InvestigationCreate,
) -> Investigation | None:

    # Verify that the incident exists.
    incident = db.get(Incident, data.incident_id)

    if incident is None:
        return None

    investigation = Investigation(
        incident_id=data.incident_id,
        status=InvestigationStatus.PENDING,
        created_at=datetime.now(timezone.utc),
    )

    try:
        db.add(investigation)
        db.commit()
        db.refresh(investigation)
        return investigation

    except Exception:
        db.rollback()
        raise

def get_investigation_by_id(
    db: Session,
    investigation_id: UUID,
) -> Investigation | None:
    return db.get(Investigation, investigation_id)


def get_investigations_by_incident(
    db: Session,
    incident_id: UUID,
) -> list[Investigation]:
    return db.query(Investigation).filter(
        Investigation.incident_id == incident_id
    ).order_by(
        Investigation.created_at.desc()
    ).all()

def update_investigation(
    db: Session,
    investigation_id: UUID,
    data: InvestigationUpdate,
) -> Investigation | None:
    investigation = db.get(Investigation, investigation_id)

    if investigation is None:
        return None

    try:
        investigation.status = data.status
        investigation.findings = data.findings
        investigation.root_cause = data.root_cause

        if data.status == InvestigationStatus.COMPLETED:
            investigation.completed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(investigation)

        return investigation

    except Exception:
        db.rollback()
        raise
    
def get_incident_logs(
    db: Session,
    incident_id: UUID,
) -> list[Log]:
    return db.query(Log).filter(
        Log.incident_id == incident_id
    ).order_by(
        Log.timestamp.desc()
    ).all()
    
def analyze_incident_logs(
    db: Session,
    incident_id: UUID,
) -> dict:

    logs = get_incident_logs(db, incident_id)
    analysis_timestamp = datetime.now(timezone.utc)
    total_logs = len(logs)

    deployment_analysis = correlate_incident_deployments(
        db,
        incident_id,
    )
    
    if total_logs < 10:
        log_volume = "LOW"
    elif total_logs <= 50:
        log_volume = "MEDIUM"
    else:
        log_volume = "HIGH"
    
    severity_counts = {
    "INFO": 0,
    "WARNING": 0,
    "ERROR": 0,
    "CRITICAL": 0,
    }
    
    for log in logs:
        severity_counts[log.level.value] += 1
    
    log_summary = (
            f"INFO: {severity_counts['INFO']}, "
            f"WARNING: {severity_counts['WARNING']}, "
            f"ERROR: {severity_counts['ERROR']}, "
            f"CRITICAL: {severity_counts['CRITICAL']}"
        )
    
    has_critical_logs = severity_counts["CRITICAL"] > 0  
    
    if has_critical_logs:
        risk_level = "HIGH"
    elif severity_counts["ERROR"] > 0:
        risk_level = "MEDIUM"
    else:
        risk_level = "LOW"
    
    
    if risk_level == "HIGH":
        recommendation = (
            "Immediately investigate critical logs and assess service impact."
    )
    elif risk_level == "MEDIUM" and log_volume == "HIGH":
        recommendation = (
        "Investigate the high volume of error logs and identify recurring failures."
    )
    elif risk_level == "MEDIUM":
        recommendation = (
        "Investigate error logs and identify the failing service."
    )
    elif log_volume == "HIGH":
        recommendation = (
        "Review the high log volume for unusual activity and recurring warnings."
    )
    else:
        recommendation = (
        "No critical errors detected. Continue monitoring the service."
    )
    
    error_logs = [
        log for log in logs
        if log.level in [LogLevel.ERROR, LogLevel.CRITICAL]
    ]

    error_rate = (
        round((len(error_logs) / total_logs) * 100, 2)
        if total_logs > 0
        else 0.0
    )
    warning_logs = [
        log for log in logs
        if log.level == LogLevel.WARNING
    ]
    
    warning_counts_by_service = {}

    for log in warning_logs:
        warning_counts_by_service[log.service_name] = (
            warning_counts_by_service.get(log.service_name, 0) + 1
    )
    
    latest_warning = warning_logs[0] if warning_logs else None
    latest_error = error_logs[0] if error_logs else None
    
    error_counts_by_service = {}

    for log in error_logs:
        error_counts_by_service[log.service_name] = (
            error_counts_by_service.get(log.service_name, 0) + 1
        )

    service_health = {}

    all_services = (
        set(error_counts_by_service)
        |   set(warning_counts_by_service)
    )

    for service_name in all_services:
        error_count = error_counts_by_service.get(service_name, 0)
        warning_count = warning_counts_by_service.get(service_name, 0)

        if error_count >= 5:
            health = "CRITICAL"
        elif error_count >= 2 or warning_count >= 5:
            health = "DEGRADED"
        else:
            health = "HEALTHY"

        risk_score = min(
            (error_count * 20) + (warning_count * 5),
            100,
        )

        if risk_score >= 50:
            service_risk_level = "HIGH"
        elif risk_score >= 25:
            service_risk_level = "MEDIUM"
        else:
            service_risk_level = "LOW"

        service_health[service_name] = {
            "error_count": error_count,
            "warning_count": warning_count,
            "health": health,
            "risk_score": risk_score,
            "risk_level": service_risk_level,
        }
        
    has_recent_deployment = deployment_analysis["has_recent_deployment"]

    related_deployments = deployment_analysis["related_deployments"]

    deployment_finding = deployment_analysis["finding"]
    
    return {
        "total_logs": len(logs),
        "incident_id": incident_id,
        "error_count": len(error_logs),
        "error_rate": error_rate,
        "latest_error": latest_error.message if latest_error else None,
        "error_counts_by_service": error_counts_by_service,
        "warning_counts_by_service": warning_counts_by_service,
        "warning_count": len(warning_logs),
        "latest_warning": latest_warning.message if latest_warning else None,
        "severity_distribution": severity_counts,
        "service_health": service_health,
        "log_summary": log_summary,
        "has_critical_logs": has_critical_logs,
        "risk_level": risk_level,
        "recommendation": recommendation,
        "analysis_timestamp": analysis_timestamp,
        "log_volume": log_volume,
        "has_recent_deployment": deployment_analysis["has_recent_deployment"],
        "related_deployments": deployment_analysis["related_deployments"],
        "deployment_finding": deployment_analysis["finding"],
        
        "structured_evidence": [
        {
            "evidence_id": str(log.id),
            "source_type": "log",
            "observation": (
                f"{log.level.value}: {log.message}"
            ),
            "observed_at": log.timestamp,
            "service_name": log.service_name,
            "incident_id": str(log.incident_id),
        }
        for log in logs
        ],
    }