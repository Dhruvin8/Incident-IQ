
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.database import SessionLocal
from app.models.deployment import Deployment


client = TestClient(app)


def create_incident(service_name):
    return client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment service failure",
            "description": "Payment requests are failing unexpectedly.",
            "service_name": service_name,
            "severity": "P1",
        },
    )


def create_deployment(service_name):
    return client.post(
        "/api/v1/deployments/",
        json={
            "service_name": service_name,
            "version": "v2.4.0",
            "environment": "production",
            "status": "SUCCESS",
        },
    )


def test_correlate_recent_deployment():
    service_name = f"payment-{uuid4().hex[:8]}"

    deployment = create_deployment(service_name)
    assert deployment.status_code == 201

    incident = create_incident(service_name)
    assert incident.status_code == 201

    incident_id = incident.json()["id"]

    response = client.get(
        f"/api/v1/deployment-correlations/incident/{incident_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["has_recent_deployment"] is True
    assert len(data["related_deployments"]) == 1
    assert data["related_deployments"][0]["version"] == "v2.4.0"
    assert data["deployment_event_count"] == 1
    assert data["distinct_version_count"] == 1
    assert "temporal correlation" in data["finding"]
    assert "not proof of causation" in data["finding"]

def test_no_recent_deployment():
    service_name = f"payment-{uuid4().hex[:8]}"

    incident = create_incident(service_name)
    incident_id = incident.json()["id"]

    response = client.get(
        f"/api/v1/deployment-correlations/incident/{incident_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["has_recent_deployment"] is False
    assert data["related_deployments"] == []
    assert "No successful production deployment" in data["finding"]
    assert data["deployment_event_count"] == 0
    assert data["distinct_version_count"] == 0


def test_deployment_from_another_service_is_not_correlated():
    deployment_service = f"payment-{uuid4().hex[:8]}"
    incident_service = f"checkout-{uuid4().hex[:8]}"

    deployment = create_deployment(deployment_service)
    assert deployment.status_code == 201

    incident = create_incident(incident_service)
    incident_id = incident.json()["id"]

    response = client.get(
        f"/api/v1/deployment-correlations/incident/{incident_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["has_recent_deployment"] is False
    assert data["related_deployments"] == []


def test_correlate_nonexistent_incident():
    incident_id = str(uuid4())

    response = client.get(
        f"/api/v1/deployment-correlations/incident/{incident_id}"
    )

    assert response.status_code == 404


def test_old_deployment_is_not_correlated():
    service_name = f"payment-{uuid4().hex[:8]}"

    incident = create_incident(service_name)
    assert incident.status_code == 201

    incident_id = incident.json()["id"]

    db: Session = SessionLocal()

    try:
        old_deployment = Deployment(
            service_name=service_name,
            version="v1.0.0",
            environment="production",
            status="SUCCESS",
            deployed_at=datetime.now(timezone.utc) - timedelta(hours=25),
        )

        db.add(old_deployment)
        db.commit()

    finally:
        db.close()

    response = client.get(
        f"/api/v1/deployment-correlations/incident/{incident_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["has_recent_deployment"] is False
    assert data["related_deployments"] == []


def test_multiple_deployment_events_same_version():
    service_name = f"payment-{uuid4().hex[:8]}"

    for _ in range(3):
        deployment = create_deployment(service_name)
        assert deployment.status_code == 201

    incident = create_incident(service_name)
    assert incident.status_code == 201

    incident_id = incident.json()["id"]

    response = client.get(
        f"/api/v1/deployment-correlations/incident/{incident_id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["deployment_event_count"] == 3
    assert data["distinct_version_count"] == 1
    assert len(data["related_deployments"]) == 3
