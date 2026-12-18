
import pytest

from app.services.metric_analysis_service import assess_metric

from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import MagicMock

from app.services.metric_analysis_service import analyze_incident_metrics

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

@pytest.mark.parametrize(
    "metric_name,value,expected_health,expected_risk",
    [
        ("cpu_usage", 50, "HEALTHY", "LOW"),
        ("cpu_usage", 70, "DEGRADED", "MEDIUM"),
        ("cpu_usage", 90, "CRITICAL", "HIGH"),
        ("memory_usage", 60, "HEALTHY", "LOW"),
        ("memory_usage", 80, "DEGRADED", "MEDIUM"),
        ("memory_usage", 95, "CRITICAL", "HIGH"),
        ("request_latency", 200, "HEALTHY", "LOW"),
        ("request_latency", 500, "DEGRADED", "MEDIUM"),
        ("request_latency", 1200, "CRITICAL", "HIGH"),
        ("error_rate", 0.5, "HEALTHY", "LOW"),
        ("error_rate", 2, "DEGRADED", "MEDIUM"),
        ("error_rate", 8, "CRITICAL", "HIGH"),
        ("db_connection_usage", 50, "HEALTHY", "LOW"),
        ("db_connection_usage", 80, "DEGRADED", "MEDIUM"),
        ("db_connection_usage", 95, "CRITICAL", "HIGH"),
    ],
)
def test_assess_metric(
    metric_name,
    value,
    expected_health,
    expected_risk,
):
    health, risk = assess_metric(metric_name, value)

    assert health == expected_health
    assert risk == expected_risk

def create_mock_metric(
    service_name,
    metric_name,
    metric_value,
    unit,
    timestamp,
):
    metric = MagicMock()
    metric.service_name = service_name
    metric.metric_name = metric_name
    metric.metric_value = metric_value
    metric.unit = unit
    metric.timestamp = timestamp
    return metric


def test_analyze_incident_metrics_without_data():
    db = MagicMock()
    incident_id = uuid4()

    result = analyze_incident_metrics(db, incident_id)

    assert result.incident_id == incident_id
    assert result.total_metrics == 0
    assert result.services_analyzed == 0
    assert result.overall_health == "UNKNOWN"
    assert result.service_health == {}


def test_analyze_incident_metrics_healthy_service(monkeypatch):
    db = MagicMock()
    incident_id = uuid4()
    timestamp = datetime.now(timezone.utc)

    metrics = [
        create_mock_metric(
            "payment-service",
            "cpu_usage",
            45,
            "%",
            timestamp,
        ),
        create_mock_metric(
            "payment-service",
            "memory_usage",
            60,
            "%",
            timestamp,
        ),
        create_mock_metric(
            "payment-service",
            "request_latency",
            200,
            "ms",
            timestamp,
        ),
    ]

    monkeypatch.setattr(
        "app.services.metric_analysis_service.get_metrics_by_incident",
        lambda db, incident_id: metrics,
    )

    result = analyze_incident_metrics(db, incident_id)

    service = result.service_health["payment-service"]

    assert result.total_metrics == 3
    assert result.services_analyzed == 1
    assert service.health == "HEALTHY"
    assert service.risk_level == "LOW"
    assert service.cpu_usage == 45
    assert result.overall_health == "HEALTHY"


def test_analyze_incident_metrics_critical_service(monkeypatch):
    db = MagicMock()
    incident_id = uuid4()
    timestamp = datetime.now(timezone.utc)

    metrics = [
        create_mock_metric(
            "payment-service",
            "cpu_usage",
            95,
            "%",
            timestamp,
        ),
        create_mock_metric(
            "payment-service",
            "memory_usage",
            60,
            "%",
            timestamp,
        ),
    ]

    monkeypatch.setattr(
        "app.services.metric_analysis_service.get_metrics_by_incident",
        lambda db, incident_id: metrics,
    )

    result = analyze_incident_metrics(db, incident_id)

    service = result.service_health["payment-service"]

    assert service.health == "CRITICAL"
    assert service.risk_level == "HIGH"
    assert service.risk_score == 100
    assert result.overall_health == "CRITICAL"
    assert result.overall_risk_level == "HIGH"


def test_analyze_incident_metrics_selects_latest_value(monkeypatch):
    db = MagicMock()
    incident_id = uuid4()
    now = datetime.now(timezone.utc)

    metrics = [
        create_mock_metric(
            "payment-service",
            "cpu_usage",
            90,
            "%",
            now,
        ),
        create_mock_metric(
            "payment-service",
            "cpu_usage",
            40,
            "%",
            now - timedelta(minutes=10),
        ),
    ]

    monkeypatch.setattr(
        "app.services.metric_analysis_service.get_metrics_by_incident",
        lambda db, incident_id: metrics,
    )

    result = analyze_incident_metrics(db, incident_id)

    service = result.service_health["payment-service"]

    assert service.cpu_usage == 90
    assert service.health == "CRITICAL"


def test_analyze_incident_metrics_multiple_services(monkeypatch):
    db = MagicMock()
    incident_id = uuid4()
    timestamp = datetime.now(timezone.utc)

    metrics = [
        create_mock_metric(
            "payment-service",
            "cpu_usage",
            95,
            "%",
            timestamp,
        ),
        create_mock_metric(
            "notification-service",
            "cpu_usage",
            40,
            "%",
            timestamp,
        ),
    ]

    monkeypatch.setattr(
        "app.services.metric_analysis_service.get_metrics_by_incident",
        lambda db, incident_id: metrics,
    )

    result = analyze_incident_metrics(db, incident_id)

    assert result.services_analyzed == 2
    assert result.service_health["payment-service"].health == "CRITICAL"
    assert result.service_health["notification-service"].health == "HEALTHY"
    assert result.overall_health == "CRITICAL"
    assert result.overall_risk_level == "HIGH"


def test_analyze_incident_metrics_unexpected_unit(monkeypatch):
    db = MagicMock()
    incident_id = uuid4()
    timestamp = datetime.now(timezone.utc)

    metrics = [
        create_mock_metric(
            "payment-service",
            "cpu_usage",
            95,
            "ms",
            timestamp,
        ),
    ]

    monkeypatch.setattr(
        "app.services.metric_analysis_service.get_metrics_by_incident",
        lambda db, incident_id: metrics,
    )

    result = analyze_incident_metrics(db, incident_id)

    service = result.service_health["payment-service"]

    assert service.health == "UNKNOWN"
    assert service.cpu_usage is None
    assert len(service.findings) == 1
    assert "unexpected unit" in service.findings[0]


def test_analyze_incident_metrics_unsupported_metric(monkeypatch):
    db = MagicMock()
    incident_id = uuid4()
    timestamp = datetime.now(timezone.utc)

    metrics = [
        create_mock_metric(
            "payment-service",
            "disk_usage",
            95,
            "%",
            timestamp,
        ),
    ]

    monkeypatch.setattr(
        "app.services.metric_analysis_service.get_metrics_by_incident",
        lambda db, incident_id: metrics,
    )

    result = analyze_incident_metrics(db, incident_id)

    service = result.service_health["payment-service"]

    assert service.health == "UNKNOWN"
    assert service.cpu_usage is None
    assert service.findings == []

def test_analyze_metrics_with_invalid_incident_id():
    response = client.get(
        "/api/v1/metrics/incident/"
        "00000000-0000-0000-0000-000000000000/analysis"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Incident not found"