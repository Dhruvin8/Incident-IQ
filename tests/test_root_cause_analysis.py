
from types import SimpleNamespace
from uuid import uuid4
from unittest.mock import patch

from app.services.root_cause_analysis_service import analyze_root_cause


def make_log_analysis(
    risk="LOW",
    recent_deployment=False,
    critical=False,
):
    return {
        "risk_level": risk,
        "has_critical_logs": critical,
        "has_recent_deployment": recent_deployment,
        "deployment_finding": (
            "A successful production deployment was detected."
        ),
        "recommendation": "Investigate application logs.",
    }


def make_metric_analysis(findings=None):
    service = SimpleNamespace(findings=findings or [])

    return SimpleNamespace(
        service_health={"payment-service": service}
    )


@patch(
    "app.services.root_cause_analysis_service.analyze_incident_metrics"
)
@patch(
    "app.services.root_cause_analysis_service.analyze_incident_logs"
)
def test_deployment_related_hypothesis(
    mock_logs,
    mock_metrics,
):
    incident_id = uuid4()

    mock_logs.return_value = make_log_analysis(
        risk="HIGH",
        recent_deployment=True,
        critical=True,
    )
    mock_metrics.return_value = make_metric_analysis()

    response = analyze_root_cause(None, incident_id)

    assert response.incident_id == incident_id
    assert len(response.hypotheses) >= 1
    assert response.hypotheses[0].title == (
        "Possible deployment-related regression"
    )


@patch(
    "app.services.root_cause_analysis_service.analyze_incident_metrics"
)
@patch(
    "app.services.root_cause_analysis_service.analyze_incident_logs"
)
def test_infrastructure_pressure_hypothesis(
    mock_logs,
    mock_metrics,
):
    incident_id = uuid4()

    mock_logs.return_value = make_log_analysis()
    mock_metrics.return_value = make_metric_analysis(
        ["cpu_usage is critical: 92.0%."]
    )

    response = analyze_root_cause(None, incident_id)

    assert any(
        hypothesis.title == "Infrastructure resource pressure"
        for hypothesis in response.hypotheses
    )


@patch(
    "app.services.root_cause_analysis_service.analyze_incident_metrics"
)
@patch(
    "app.services.root_cause_analysis_service.analyze_incident_logs"
)
def test_application_failure_hypothesis(
    mock_logs,
    mock_metrics,
):
    incident_id = uuid4()

    mock_logs.return_value = make_log_analysis(risk="HIGH")
    mock_metrics.return_value = make_metric_analysis()

    response = analyze_root_cause(None, incident_id)

    assert any(
        hypothesis.title == "Application or dependency failure"
        for hypothesis in response.hypotheses
    )


@patch(
    "app.services.root_cause_analysis_service.analyze_incident_metrics"
)
@patch(
    "app.services.root_cause_analysis_service.analyze_incident_logs"
)
def test_insufficient_evidence(
    mock_logs,
    mock_metrics,
):
    incident_id = uuid4()

    mock_logs.return_value = make_log_analysis()
    mock_metrics.return_value = make_metric_analysis()

    response = analyze_root_cause(None, incident_id)

    assert response.hypotheses == []
    assert response.confidence_score == 0.0
    assert "Insufficient evidence" in response.most_likely_cause


@patch(
    "app.services.root_cause_analysis_service.analyze_incident_metrics"
)
@patch(
    "app.services.root_cause_analysis_service.analyze_incident_logs"
)
def test_hypotheses_are_sorted_by_confidence(
    mock_logs,
    mock_metrics,
):
    incident_id = uuid4()

    mock_logs.return_value = make_log_analysis(
        risk="HIGH",
        recent_deployment=True,
    )
    mock_metrics.return_value = make_metric_analysis(
        ["cpu_usage is critical: 92.0%."]
    )

    response = analyze_root_cause(None, incident_id)

    scores = [
        hypothesis.confidence_score
        for hypothesis in response.hypotheses
    ]

    assert scores == sorted(scores, reverse=True)
