
from datetime import datetime, timezone
from unittest.mock import MagicMock, patch
from uuid import uuid4
from uuid import UUID

from app.services.unified_investigation_service import analyze_incident


def test_unified_analysis_combines_critical_evidence():
    incident_id = uuid4()

    log_analysis = {
        "risk_level": "HIGH",
        "recommendation": "Critical logs detected.",
        "has_recent_deployment": True,
        "deployment_finding": "A recent production deployment was detected.",
    }

    metric_analysis = MagicMock()
    metric_analysis.overall_risk_level = "HIGH"
    metric_analysis.overall_health = "CRITICAL"
    metric_analysis.service_health = {}

    with (
        patch(
            "app.services.unified_investigation_service.analyze_incident_logs",
            return_value=log_analysis,
        ),
        patch(
            "app.services.unified_investigation_service.analyze_incident_metrics",
            return_value=metric_analysis,
        ),
    ):
        result = analyze_incident(MagicMock(), incident_id)

    assert result.incident_id == incident_id
    assert result.overall_risk_level == "HIGH"
    assert result.overall_health == "CRITICAL"
    assert result.log_risk_level == "HIGH"
    assert result.metric_risk_level == "HIGH"
    assert result.has_recent_deployment is True
    assert result.recommendation.startswith("Immediately investigate")


def test_unified_analysis_combines_medium_risk():
    incident_id = uuid4()

    log_analysis = {
        "risk_level": "LOW",
        "recommendation": "No critical errors detected.",
        "has_recent_deployment": False,
        "deployment_finding": "No recent deployments found.",
    }

    metric_analysis = MagicMock()
    metric_analysis.overall_risk_level = "MEDIUM"
    metric_analysis.overall_health = "DEGRADED"
    metric_analysis.service_health = {}

    with (
        patch(
            "app.services.unified_investigation_service.analyze_incident_logs",
            return_value=log_analysis,
        ),
        patch(
            "app.services.unified_investigation_service.analyze_incident_metrics",
            return_value=metric_analysis,
        ),
    ):
        result = analyze_incident(MagicMock(), incident_id)

    assert result.overall_risk_level == "MEDIUM"
    assert result.overall_health == "DEGRADED"
    assert result.recommendation.startswith("Investigate degraded")


def test_unified_analysis_without_metrics():
    incident_id = uuid4()

    log_analysis = {
        "risk_level": "LOW",
        "recommendation": "No critical errors detected.",
        "has_recent_deployment": False,
        "deployment_finding": "No recent deployments found.",
    }

    metric_analysis = MagicMock()
    metric_analysis.overall_risk_level = "LOW"
    metric_analysis.overall_health = "UNKNOWN"
    metric_analysis.service_health = {}

    with (
        patch(
            "app.services.unified_investigation_service.analyze_incident_logs",
            return_value=log_analysis,
        ),
        patch(
            "app.services.unified_investigation_service.analyze_incident_metrics",
            return_value=metric_analysis,
        ),
    ):
        result = analyze_incident(MagicMock(), incident_id)

    assert result.overall_risk_level == "LOW"
    assert result.overall_health == "HEALTHY"
    assert result.metric_risk_level == "LOW"

def test_unified_analysis_includes_metric_findings():
    incident_id = uuid4()

    log_analysis = {
        "risk_level": "LOW",
        "recommendation": "No critical errors detected.",
        "has_recent_deployment": False,
        "deployment_finding": "No recent deployments found.",
    }

    service = MagicMock()
    service.risk_level = "HIGH"
    service.findings = ["cpu_usage is critical: 92%."]

    metric_analysis = MagicMock()
    metric_analysis.overall_risk_level = "HIGH"
    metric_analysis.overall_health = "CRITICAL"
    metric_analysis.service_health = {
        "payment-service": service,
    }

    with (
        patch(
            "app.services.unified_investigation_service.analyze_incident_logs",
            return_value=log_analysis,
        ),
        patch(
            "app.services.unified_investigation_service.analyze_incident_metrics",
            return_value=metric_analysis,
        ),
    ):
        result = analyze_incident(MagicMock(), incident_id)

    assert len(result.findings) == 1
    assert result.findings[0].source == "METRICS"
    assert result.findings[0].severity == "HIGH"
    assert "payment-service" in result.findings[0].description


def test_unified_analysis_includes_deployment_findings():
    incident_id = uuid4()

    log_analysis = {
        "risk_level": "LOW",
        "recommendation": "No critical errors detected.",
        "has_recent_deployment": True,
        "deployment_finding": "A recent production deployment was detected.",
    }

    metric_analysis = MagicMock()
    metric_analysis.overall_risk_level = "LOW"
    metric_analysis.overall_health = "HEALTHY"
    metric_analysis.service_health = {}

    with (
        patch(
            "app.services.unified_investigation_service.analyze_incident_logs",
            return_value=log_analysis,
        ),
        patch(
            "app.services.unified_investigation_service.analyze_incident_metrics",
            return_value=metric_analysis,
        ),
    ):
        result = analyze_incident(MagicMock(), incident_id)

    deployment_findings = [
        finding for finding in result.findings
        if finding.source == "DEPLOYMENTS"
    ]

    assert len(deployment_findings) == 1
    assert deployment_findings[0].severity == "LOW"
    assert "recent production deployment" in (
        deployment_findings[0].description
    )

def test_unified_analysis_assigns_severity_per_metric_finding():
    from types import SimpleNamespace

    metric_analysis = SimpleNamespace(
        overall_risk_level="HIGH",
        overall_health="CRITICAL",
        service_health={
            "payment-service": SimpleNamespace(
                risk_level="HIGH",
                findings=[
                    "memory_usage is degraded: 82.0%.",
                    "cpu_usage is critical: 92.0%.",
                ],
            )
        },
    )

    log_analysis = {
        "risk_level": "LOW",
        "has_recent_deployment": False,
        "deployment_finding": "",
        "recommendation": "No critical errors detected.",
    }

    with (
        patch(
            "app.services.unified_investigation_service.analyze_incident_logs",
            return_value=log_analysis,
        ),
        patch(
            "app.services.unified_investigation_service.analyze_incident_metrics",
            return_value=metric_analysis,
        ),
    ):
        result = analyze_incident(
            MagicMock(),
            UUID("7ee48e23-ad7b-4343-86be-cce1a730ff6a"),
        )

    metric_findings = [
        finding for finding in result.findings
        if finding.source == "METRICS"
    ]

    assert [finding.severity for finding in metric_findings] == [
        "MEDIUM",
        "HIGH",
    ]