
from datetime import timedelta
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.models.deployment import Deployment


def correlate_incident_deployments(
    db: Session,
    incident_id: UUID,
) -> dict:

    incident = (
        db.query(Incident)
        .filter(Incident.id == incident_id)
        .first()
    )

    if incident is None:
        raise ValueError("Incident not found")

    correlation_window = incident.created_at - timedelta(hours=24)

    deployments = (
        db.query(Deployment)
        .filter(
            Deployment.service_name == incident.service_name,
            Deployment.environment == "production",
            Deployment.status == "SUCCESS",
            Deployment.deployed_at >= correlation_window,
            Deployment.deployed_at <= incident.created_at,
        )
        .order_by(Deployment.deployed_at.desc())
        .all()
    )

    related_deployments = [
        {
            "deployment_id": deployment.id,
            "version": deployment.version,
            "environment": deployment.environment,
            "status": deployment.status,
            "deployed_at": deployment.deployed_at,
        }
        for deployment in deployments
    ]

    deployment_event_count = len(related_deployments)

    distinct_version_count = len(
        {
            deployment["version"]
            for deployment in related_deployments
        }
    )

    has_recent_deployment = deployment_event_count > 0

    if has_recent_deployment:
        finding = (
            f"{deployment_event_count} successful production "
            f"deployment event(s) across {distinct_version_count} "
            "distinct version(s) were detected within 24 hours "
            "before the incident. Repeated deployments of the same "
            "version are counted as separate events. This is temporal "
            "correlation, not proof of causation."
        )
    else:
        finding = (
            "No successful production deployment was detected "
            "within 24 hours before the incident."
        )

    return {
        "incident_id": incident.id,
        "service_name": incident.service_name,
        "incident_created_at": incident.created_at,
        "related_deployments": related_deployments,
        "has_recent_deployment": has_recent_deployment,
        "deployment_event_count": deployment_event_count,
        "distinct_version_count": distinct_version_count,
        "finding": finding,
    }
