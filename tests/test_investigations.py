from unittest import result
from uuid import uuid4
from datetime import datetime, timedelta, timezone
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_investigation():
    # First, create an incident.
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Investigation Test Incident",
            "description": "Testing investigation creation",
            "service_name": "Payment API",
            "severity": "P2",
        },
    )

    assert incident_response.status_code == 201

    incident_id = incident_response.json()["id"]

    # Now create an investigation for that incident.
    response = client.post(
        "/api/v1/investigations/",
        json={"incident_id": incident_id},
    )

    assert response.status_code == 201

    data = response.json()

    assert data["incident_id"] == incident_id
    assert data["status"] == "PENDING"
    assert data["findings"] is None
    assert data["root_cause"] is None


def test_get_investigation_by_id():
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Investigation Retrieval Test",
            "description": "Testing investigation retrieval",
            "service_name": "Payment API",
            "severity": "P2",
        },
    )

    incident_id = incident_response.json()["id"]

    create_response = client.post(
        "/api/v1/investigations/",
        json={"incident_id": incident_id},
    )

    investigation_id = create_response.json()["id"]

    response = client.get(
        f"/api/v1/investigations/{investigation_id}"
    )

    assert response.status_code == 200
    assert response.json()["id"] == investigation_id


def test_get_investigations_by_incident():
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Investigation List Test",
            "description": "Testing investigations by incident",
            "service_name": "Payment API",
            "severity": "P2",
        },
    )

    incident_id = incident_response.json()["id"]

    client.post(
        "/api/v1/investigations/",
        json={"incident_id": incident_id},
    )

    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["incident_id"] == incident_id


def test_get_nonexistent_investigation():
    investigation_id = str(uuid4())

    response = client.get(
        f"/api/v1/investigations/{investigation_id}"
    )

    assert response.status_code == 404

def test_update_investigation():
    # Create an incident.
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Investigation Update Test",
            "description": "Testing investigation status update",
            "service_name": "Payment API",
            "severity": "P2",
        },
    )

    incident_id = incident_response.json()["id"]

    # Create an investigation.
    create_response = client.post(
        "/api/v1/investigations/",
        json={"incident_id": incident_id},
    )

    investigation_id = create_response.json()["id"]

    # Update the investigation.
    response = client.patch(
        f"/api/v1/investigations/{investigation_id}",
        json={
            "status": "COMPLETED",
            "findings": "Database connection timeouts detected.",
            "root_cause": "Connection pool exhaustion.",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "COMPLETED"
    assert data["findings"] == "Database connection timeouts detected."
    assert data["root_cause"] == "Connection pool exhaustion."
    assert data["completed_at"] is not None

def test_get_incident_logs():
    # Create an incident.
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Log Evidence Test",
            "description": "Testing incident log retrieval",
            "service_name": "Payment API",
            "severity": "P1",
        },
    )

    incident_id = incident_response.json()["id"]

    # Create a log associated with the incident.
    log_response = client.post(
        "/api/v1/logs/",
        json={
            "service_name": "Payment API",
            "level": "ERROR",
            "message": "Database connection timeout",
            "incident_id": incident_id,
        },
    )

    assert log_response.status_code == 201

    # Retrieve logs through the investigation API.
    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/logs"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["message"] == "Database connection timeout"
    assert response.json()[0]["incident_id"] == incident_id
    
def test_create_investigation_for_nonexistent_incident():
    response = client.post(
        "/api/v1/investigations/",
        json={"incident_id": str(uuid4())},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"
    
def test_analyze_incident_logs():
    # Create an incident.
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment API failure",
            "description": "Payment service is returning errors",
            "service_name": "payment-service",
            "severity": "P1",
        },
    )

    incident_id = incident_response.json()["id"]

    # Add an error log.
    client.post(
        "/api/v1/logs/",
        json={
            "service_name": "payment-service",
            "level": "ERROR",
            "message": "Database connection timeout",
            "incident_id": incident_id,
        },
    )
    
    client.post(
        "/api/v1/logs/",
        json={
            "service_name": "notification-service",
            "level": "CRITICAL",
            "message": "Notification worker crashed",
            "incident_id": incident_id,
        },
        )

    client.post(
        "/api/v1/logs/",
        json={
            "service_name": "payment-service",
            "level": "WARNING",
            "message": "Database query latency is increasing",
            "incident_id": incident_id,
        },
    )
    
    # Request the investigation analysis.
    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )


    
    assert response.status_code == 200

    result = response.json()

    assert result["total_logs"] == 3
    assert result["log_volume"] == "LOW"
    assert result["error_count"] == 2
    assert result["error_rate"] == 66.67
    assert result["warning_count"] == 1
    assert result["incident_id"] == incident_id
    
    assert result["latest_error"] == "Notification worker crashed"
    assert result["latest_warning"] == "Database query latency is increasing"

    assert result["error_counts_by_service"] == {
        "payment-service": 1,
        "notification-service": 1,
    }
    
    assert result["error_counts_by_service"] == {
        "payment-service": 1,
        "notification-service": 1,
    }
    assert result["has_critical_logs"] is True
    
    assert result["risk_level"] == "HIGH"
    assert result["analysis_timestamp"] is not None
    parsed_timestamp = datetime.fromisoformat(
    result["analysis_timestamp"]
    )

    assert parsed_timestamp.tzinfo is not None
    
    assert result["recommendation"] == (
        "Immediately investigate critical logs and assess service impact."
    )
    
    assert result["service_health"]["payment-service"] == {
        "error_count": 1,
        "warning_count": 1,
        "health": "HEALTHY",
        "risk_score": 25,
        "risk_level": "MEDIUM",
    }

    assert result["service_health"]["notification-service"] == {
        "error_count": 1,
        "warning_count": 0,
        "health": "HEALTHY",
        "risk_score": 20,
        "risk_level": "LOW",
    }
    
    assert result["severity_distribution"] == {
    "INFO": 0,
    "WARNING": 1,
    "ERROR": 1,
    "CRITICAL": 1,
    }
    
    assert result["log_summary"] == (
        "INFO: 0, WARNING: 1, ERROR: 1, CRITICAL: 1"
    )

def test_analyze_incident_logs_medium_risk():
    # Create an incident.
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment API latency",
            "description": "Payment service is experiencing errors",
            "service_name": "payment-service",
            "severity": "P2",
        },
    )

    incident_id = incident_response.json()["id"]

    # Add an ERROR log, but no CRITICAL logs.
    client.post(
        "/api/v1/logs/",
        json={
            "service_name": "payment-service",
            "level": "ERROR",
            "message": "Database connection timeout",
            "incident_id": incident_id,
        },
    )

    # Request the investigation analysis.
    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["risk_level"] == "MEDIUM"
    assert result["has_critical_logs"] is False
    assert result["recommendation"] == (
        "Investigate error logs and identify the failing service."
    )


def test_analyze_incident_logs_low_risk():
    # Create an incident.
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment API monitoring",
            "description": "Checking normal payment service activity",
            "service_name": "payment-service",
            "severity": "P3",
        },
    )

    incident_id = incident_response.json()["id"]

    # Add a WARNING log without ERROR or CRITICAL logs.
    client.post(
        "/api/v1/logs/",
        json={
            "service_name": "payment-service",
            "level": "WARNING",
            "message": "Database query latency is increasing",
            "incident_id": incident_id,
        },
    )

    # Request the investigation analysis.
    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["risk_level"] == "LOW"
    assert result["has_critical_logs"] is False
    assert result["recommendation"] == (
        "No critical errors detected. Continue monitoring the service."
    )


def test_analyze_incident_logs_medium_volume():
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment API monitoring",
            "description": "Testing medium log volume classification",
            "service_name": "payment-service",
            "severity": "P2",
        },
    )
    incident_id = incident_response.json()["id"]

    for i in range(10):
        client.post(
            "/api/v1/logs/",
            json={
                "service_name": "payment-service",
                "level": "INFO",
                "message": f"Payment service log {i}",
                "incident_id": incident_id,
            },
        )

    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )

    assert response.status_code == 200
    result = response.json()
    assert result["total_logs"] == 10
    assert result["log_volume"] == "MEDIUM"


def test_analyze_incident_logs_high_volume():
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment API monitoring",
            "description": "Testing high log volume classification",
            "service_name": "payment-service",
            "severity": "P2",
        },
    )
    incident_id = incident_response.json()["id"]

    for i in range(51):
        client.post(
            "/api/v1/logs/",
            json={
                "service_name": "payment-service",
                "level": "INFO",
                "message": f"Payment service log {i}",
                "incident_id": incident_id,
            },
        )

    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )

    assert response.status_code == 200
    result = response.json()
    assert result["total_logs"] == 51
    assert result["log_volume"] == "HIGH"


def test_analyze_incident_logs_zero_volume():
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Empty log test",
            "description": "Testing incident with no logs",
            "service_name": "payment-service",
            "severity": "P3",
        },
    )
    incident_id = incident_response.json()["id"]

    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["total_logs"] == 0
    assert result["error_count"] == 0
    assert result["error_rate"] == 0.0
    assert result["log_volume"] == "LOW"
    assert result["risk_level"] == "LOW"
    
    
def test_analyze_nonexistent_incident():
    response = client.get(
        "/api/v1/investigations/incident/"
        "00000000-0000-0000-0000-000000000000/analysis"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"
    
def test_warning_heavy_service_marked_degraded():
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Notification service monitoring",
            "description": "Testing warning-based service health",
            "service_name": "notification-service",
            "severity": "P2",
        },
    )

    incident_id = incident_response.json()["id"]

    for i in range(5):
        client.post(
            "/api/v1/logs/",
            json={
                "service_name": "notification-service",
                "level": "WARNING",
                "message": f"Notification warning {i}",
                "incident_id": incident_id,
            },
        )

    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["service_health"]["notification-service"] == {
        "error_count": 0,
        "warning_count": 5,
        "health": "DEGRADED",
        "risk_score": 25,
        "risk_level": "MEDIUM",
    }
    

def test_analyze_incident_logs_with_recent_deployment():
    # Create a successful production deployment first.
    deployment_response = client.post(
        "/api/v1/deployments/",
        json={
            "service_name": "payment-deployment-test",
            "version": "v2.1.0",
            "environment": "production",
            "status": "SUCCESS",
        },
    )

    assert deployment_response.status_code == 201

    # Create the incident after the deployment.
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment deployment failure",
            "description": "Payment service failed after deployment",
            "service_name": "payment-deployment-test",
            "severity": "P1",
        },
    )

    incident_id = incident_response.json()["id"]

    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["has_recent_deployment"] is True
    assert len(result["related_deployments"]) >= 1

    assert any(
        deployment["version"] == "v2.1.0"
        and deployment["environment"] == "production"
        and deployment["status"] == "SUCCESS"
        for deployment in result["related_deployments"]
    )
    assert result["related_deployments"][0]["version"] == "v2.1.0"
    assert result["related_deployments"][0]["environment"] == "production"
    assert result["related_deployments"][0]["status"] == "SUCCESS"
    assert "successful production deployment event(s)" in (
    result["deployment_finding"]
    )

    assert "distinct version(s)" in result["deployment_finding"]

    assert "temporal correlation" in result["deployment_finding"]

    assert "not proof of causation" in result["deployment_finding"]


def test_analyze_incident_logs_without_recent_deployment():
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Payment service monitoring",
            "description": "Testing incident without deployment history",
            "service_name": "payment-no-deployment-test",
            "severity": "P2",
        },
    )

    incident_id = incident_response.json()["id"]

    response = client.get(
        f"/api/v1/investigations/incident/{incident_id}/analysis"
    )

    assert response.status_code == 200

    result = response.json()

    assert result["has_recent_deployment"] is False
    assert result["related_deployments"] == []
    assert result["deployment_finding"] == (
        "No successful production deployment was detected "
        "within 24 hours before the incident."
    )
