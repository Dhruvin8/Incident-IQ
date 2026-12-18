
from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_generate_payment_failure_scenario():
    response = client.post(
        "/api/v1/scenarios/",
        json={
            "scenario": "PAYMENT_FAILURE_AFTER_DEPLOYMENT",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["scenario"] == "PAYMENT_FAILURE_AFTER_DEPLOYMENT"
    assert data["logs_created"] == 5
    assert data["message"] == (
        "Payment failure scenario generated successfully."
    )
    assert "incident_id" in data


def test_scenario_creates_incident_and_logs():
    response = client.post(
        "/api/v1/scenarios/",
        json={
            "scenario": "PAYMENT_FAILURE_AFTER_DEPLOYMENT",
        },
    )

    assert response.status_code == 200

    incident_id = response.json()["incident_id"]

    incident_response = client.get(
        f"/api/v1/incidents/{incident_id}"
    )

    assert incident_response.status_code == 200
    assert incident_response.json()["severity"] == "P1"

    logs_response = client.get(
        f"/api/v1/logs/incident/{incident_id}"
    )

    assert logs_response.status_code == 200

    logs = logs_response.json()

    assert len(logs) == 5

    levels = {log["level"] for log in logs}

    assert levels == {"ERROR", "WARNING", "CRITICAL"}


def test_invalid_scenario_type():
    response = client.post(
        "/api/v1/scenarios/",
        json={
            "scenario": "UNKNOWN_SCENARIO",
        },
    )

    assert response.status_code == 422
