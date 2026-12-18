
from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.deployment import Deployment
from app.models.incident import Incident
from app.models.log import Log
from app.models.metric import Metric
from app.schemas.investigation import (
    IncidentTimelineEvent,
    IncidentTimelineResponse,
)


METRIC_THRESHOLDS = {
    "cpu_usage": (70, 85),
    "memory_usage": (75, 90),
    "request_latency": (300, 1000),
    "error_rate": (1, 5),
    "db_connection_usage": (70, 90),
}


def get_metric_severity(metric: Metric) -> str:
    thresholds = METRIC_THRESHOLDS.get(metric.metric_name)

    if thresholds is None:
        return "INFO"

    degraded_threshold, critical_threshold = thresholds

    if metric.metric_value >= critical_threshold:
        return "CRITICAL"

    if metric.metric_value >= degraded_threshold:
        return "WARNING"

    return "INFO"


def analyze_incident_timeline(
    db: Session,
    incident_id: UUID,
) -> IncidentTimelineResponse:
    incident = db.query(Incident).filter(
        Incident.id == incident_id
    ).first()

    if incident is None:
        raise ValueError("Incident not found")

    window_start = incident.created_at - timedelta(hours=24)

    events = []

    logs = (
        db.query(Log)
        .filter(Log.incident_id == incident_id)
        .all()
    )

    for log in logs:
        events.append(
            IncidentTimelineEvent(
                source="LOGS",
                timestamp=log.timestamp,
                service_name=log.service_name,
                severity=log.level.value,
                description=log.message,
            )
        )

    metrics = (
        db.query(Metric)
        .filter(Metric.incident_id == incident_id)
        .all()
    )

    for metric in metrics:
        events.append(
            IncidentTimelineEvent(
                source="METRICS",
                timestamp=metric.timestamp,
                service_name=metric.service_name,
                severity=get_metric_severity(metric),
                description=(
                    f"{metric.metric_name}: "
                    f"{metric.metric_value} {metric.unit}"
                ),
            )
        )

    deployments = (
        db.query(Deployment)
        .filter(
            Deployment.service_name == incident.service_name,
            Deployment.environment == "production",
            Deployment.deployed_at >= window_start,
            Deployment.deployed_at <= incident.created_at,
        )
        .all()
    )

    deployment_severities = {
        "SUCCESS": "INFO",
        "FAILED": "ERROR",
        "ROLLED_BACK": "WARNING",
    }

    for deployment in deployments:
        events.append(
            IncidentTimelineEvent(
                source="DEPLOYMENTS",
                timestamp=deployment.deployed_at,
                service_name=deployment.service_name,
                severity=deployment_severities.get(
                    deployment.status,
                    "INFO",
                ),
                description=(
                    f"Deployment {deployment.version} "
                    f"in {deployment.environment}: "
                    f"{deployment.status}"
                ),
            )
        )

    events.sort(key=lambda event: event.timestamp)

    return IncidentTimelineResponse(
        incident_id=incident_id,
        total_events=len(events),
        events=events,
        analysis_timestamp=datetime.now(timezone.utc),
    )
