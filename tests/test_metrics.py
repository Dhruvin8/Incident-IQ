
from uuid import uuid4

from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_create_metric():
    response = client.post(
        "/api/v1/metrics/",
        json={
            "service_name": "payment-service",
            "metric_name": "cpu_usage",
            "metric_value": 92.5,
            "unit": "percent",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["service_name"] == "payment-service"
    assert data["metric_name"] == "cpu_usage"
    assert data["metric_value"] == 92.5
    assert data["unit"] == "percent"
    assert data["id"] is not None
    assert data["timestamp"] is not None
    assert data["incident_id"] is None


def test_get_all_metrics():
    client.post(
        "/api/v1/metrics/",
        json={
            "service_name": "payment-service",
            "metric_name": "memory_usage",
            "metric_value": 85.0,
            "unit": "percent",
        },
    )

    response = client.get("/api/v1/metrics/")

    assert response.status_code == 200
    assert any(
        metric["metric_name"] == "memory_usage"
        for metric in response.json()
    )


def test_get_metrics_by_service():
    client.post(
        "/api/v1/metrics/",
        json={
            "service_name": "notification-service",
            "metric_name": "cpu_usage",
            "metric_value": 70.0,
            "unit": "percent",
        },
    )

    response = client.get(
        "/api/v1/metrics/service/notification-service"
    )

    assert response.status_code == 200
    assert len(response.json()) >= 1
    assert all(
        metric["service_name"] == "notification-service"
        for metric in response.json()
    )


def test_get_metrics_by_incident():
    incident_response = client.post(
        "/api/v1/incidents/",
        json={
            "title": "Metric association test",
            "description": "Testing metrics associated with incidents",
            "service_name": "payment-service",
            "severity": "P2",
        },
    )

    incident_id = incident_response.json()["id"]

    metric_response = client.post(
        "/api/v1/metrics/",
        json={
            "service_name": "payment-service",
            "metric_name": "latency",
            "metric_value": 1500.0,
            "unit": "ms",
            "incident_id": incident_id,
        },
    )

    assert metric_response.status_code == 201

    response = client.get(
        f"/api/v1/metrics/incident/{incident_id}"
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]["incident_id"] == incident_id


def test_create_metric_with_negative_value():
    response = client.post(
        "/api/v1/metrics/",
        json={
            "service_name": "payment-service",
            "metric_name": "cpu_usage",
            "metric_value": -10,
            "unit": "percent",
        },
    )

    assert response.status_code == 422

def test_create_metric_with_invalid_incident_id():
    response = client.post(
        "/api/v1/metrics/",
        json={
            "service_name": "payment-service",
            "metric_name": "cpu_usage",
            "metric_value": 92,
            "unit": "%",
            "incident_id": "00000000-0000-0000-0000-000000000000",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"