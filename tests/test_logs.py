
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_create_log():
    response = client.post(
        "/api/v1/logs/",
        json={
            "service_name": "Test Payment API",
            "level": "ERROR",
            "message": "Database connection timeout",
            "incident_id": None,
        },
    )

    assert response.status_code == 201

    data = response.json()
    assert data["service_name"] == "Test Payment API"
    assert data["level"] == "ERROR"
    assert data["message"] == "Database connection timeout"


def test_get_all_logs():
    response = client.get("/api/v1/logs/")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_filter_logs_by_service():
    response = client.get(
        "/api/v1/logs/service/Test%20Payment%20API"
    )

    assert response.status_code == 200

    for log in response.json():
        assert log["service_name"] == "Test Payment API"


def test_filter_logs_by_level():
    response = client.get("/api/v1/logs/level/ERROR")

    assert response.status_code == 200

    for log in response.json():
        assert log["level"] == "ERROR"


def test_filter_logs_by_incident():
    incident_id = str(uuid4())

    response = client.get(
        f"/api/v1/logs/incident/{incident_id}"
    )

    assert response.status_code == 200
    assert response.json() == []


def test_invalid_log_level():
    response = client.get("/api/v1/logs/level/INVALID")

    assert response.status_code == 422
