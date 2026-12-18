
from datetime import datetime, timedelta, timezone
from uuid import uuid4
from unittest.mock import MagicMock

import pytest

from app.models.deployment import Deployment
from app.models.incident import Incident
from app.models.log import Log
from app.models.metric import Metric
from app.services.incident_timeline_service import (
    analyze_incident_timeline,
    get_metric_severity,
)


def test_get_metric_severity():
    metric = MagicMock()
    metric.metric_name = "cpu_usage"

    metric.metric_value = 90
    assert get_metric_severity(metric) == "CRITICAL"

    metric.metric_value = 75
    assert get_metric_severity(metric) == "WARNING"

    metric.metric_value = 50
    assert get_metric_severity(metric) == "INFO"


def test_unknown_metric_severity():
    metric = MagicMock()
    metric.metric_name = "unknown_metric"
    metric.metric_value = 100

    assert get_metric_severity(metric) == "INFO"


def test_timeline_rejects_nonexistent_incident():
    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = None

    with pytest.raises(ValueError, match="Incident not found"):
        analyze_incident_timeline(db, uuid4())


def test_timeline_combines_and_sorts_events():
    incident_id = uuid4()
    incident_time = datetime.now(timezone.utc)
    db = MagicMock()
    incident = MagicMock()
    incident.id = incident_id
    incident.service_name = "payment-service"
    incident.created_at = incident_time

    log = MagicMock()
    log.timestamp = incident_time - timedelta(minutes=5)
    log.service_name = "payment-service"
    log.level.value = "ERROR"
    log.message = "Payment request failed"

    metric = MagicMock()
    metric.timestamp = incident_time - timedelta(minutes=3)
    metric.service_name = "payment-service"
    metric.metric_name = "cpu_usage"
    metric.metric_value = 92.0
    metric.unit = "%"

    deployment = MagicMock()
    deployment.deployed_at = incident_time - timedelta(minutes=1)
    deployment.service_name = "payment-service"
    deployment.version = "v2.1.0"
    deployment.environment = "production"
    deployment.status = "SUCCESS"

    db.query.return_value.filter.return_value.first.return_value = incident

    db.query.return_value.filter.return_value.all.side_effect = [
        [log],
        [metric],
        [deployment],
    ]

    response = analyze_incident_timeline(db, incident_id)

    assert response.incident_id == incident_id
    assert response.total_events == 3

    assert [event.source for event in response.events] == [
        "LOGS",
        "METRICS",
        "DEPLOYMENTS",
    ]

    assert [event.timestamp for event in response.events] == sorted(
        event.timestamp for event in response.events
    )

    assert response.events[0].severity == "ERROR"
    assert response.events[1].severity == "CRITICAL"
    assert response.events[2].severity == "INFO"


def test_timeline_with_no_evidence():
    incident_id = uuid4()

    incident = MagicMock()
    incident.id = incident_id
    incident.service_name = "payment-service"
    incident.created_at = datetime.now(timezone.utc)

    db = MagicMock()
    db.query.return_value.filter.return_value.first.return_value = incident
    db.query.return_value.filter.return_value.all.return_value = []

    response = analyze_incident_timeline(db, incident_id)

    assert response.incident_id == incident_id
    assert response.total_events == 0
    assert response.events == []
