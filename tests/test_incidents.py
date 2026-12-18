
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def create_test_incident():
    payload = {
        "title": "Payment API returning 500 errors",
        "description": "Payment requests are failing after a recent deployment.",
        "service_name": "Payment API",
        "severity": "P1",
    }

    return client.post("/api/v1/incidents/", json=payload)


def test_create_incident():
    response = create_test_incident()

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Payment API returning 500 errors"
    assert data["severity"] == "P1"
    assert data["status"] == "OPEN"
    assert "id" in data


def test_get_all_incidents():
    created = create_test_incident()
    incident_id = created.json()["id"]

    response = client.get("/api/v1/incidents/")

    assert response.status_code == 200

    incident_ids = [incident["id"] for incident in response.json()]

    assert incident_id in incident_ids


def test_get_incident_by_id():
    created = create_test_incident()
    incident_id = created.json()["id"]

    response = client.get(f"/api/v1/incidents/{incident_id}")

    assert response.status_code == 200
    assert response.json()["id"] == incident_id


def test_update_incident_status():
    created = create_test_incident()
    incident_id = created.json()["id"]

    response = client.patch(
        f"/api/v1/incidents/{incident_id}",
        json={"status": "INVESTIGATING"},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "INVESTIGATING"


def test_get_nonexistent_incident():
    random_id = str(uuid4())

    response = client.get(f"/api/v1/incidents/{random_id}")

    assert response.status_code == 404


def test_invalid_incident_severity():
    payload = {
        "title": "Payment API failure",
        "description": "Payment requests are failing unexpectedly.",
        "service_name": "Payment API",
        "severity": "P5",
    }

    response = client.post("/api/v1/incidents/", json=payload)

    assert response.status_code == 422
