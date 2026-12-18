
from uuid import uuid4
from unittest.mock import patch
from datetime import datetime

from app.services.investigation_graph_service import (
    run_multi_agent_investigation,
)

from app.schemas.investigation import StructuredEvidence

@patch(
    "app.services.investigation_graph_service.analyze_root_cause_with_llm"
)
@patch(
    "app.services.investigation_graph_service.correlate_incident_deployments"
)
@patch(
    "app.services.investigation_graph_service.analyze_incident_metrics"
)
@patch(
    "app.services.investigation_graph_service.analyze_incident_logs"
)
def test_multi_agent_investigation(
    mock_logs,
    mock_metrics,
    mock_deployments,
    mock_llm,
):
    incident_id = uuid4()
    mock_llm.side_effect = Exception("Simulated LLM failure")

    mock_logs.return_value = {
        "risk_level": "HIGH",
        "has_critical_logs": True,
        "has_recent_deployment": True,
        "deployment_finding": "Recent deployment detected.",
        "recommendation": "Investigate critical errors.",
    }

    mock_metrics.return_value = type(
        "MetricAnalysis",
        (),
        {
            "service_health": {
                "payment-service": type(
                    "ServiceHealth",
                    (),
                    {"findings": ["cpu_usage is critical: 92.0%."]},
                )()
            }
        },
    )()

    mock_deployments.return_value = {
            "finding": (
                "96 successful production deployment event(s) "
                "across 1 distinct version(s) were detected."
            ),
            "incident_id": str(incident_id),
            "service_name": "payment-service",
            "related_deployments": [
                {
                    "deployment_id": str(uuid4()),
                    "version": "v2.4.0",
                    "environment": "production",
                    "status": "SUCCESS",
                    "deployed_at": "2026-12-18T09:00:00+00:00",
                }
            ],
        }

    result = run_multi_agent_investigation(None, incident_id)

    assert result["incident_id"] == str(incident_id)
    assert result["log_findings"]
    assert result["metric_findings"]
    assert result["deployment_findings"]
    assert result["root_cause_hypotheses"]
    assert any(
        hypothesis["title"] == (
            "Possible deployment-related regression"
        )
        for hypothesis in result["root_cause_hypotheses"]
    )
    assert result["evidence_quality"]
    assert result["evidence_quality"]["completeness_score"] == 1.0
    assert result["evidence_quality"]["relevance_score"] == 1.0
    assert result["evidence_quality"]["quality_score"] == 0.9

    scores = [
        hypothesis["confidence_score"]
        for hypothesis in result["root_cause_hypotheses"]
    ]
    assert scores == sorted(scores, reverse=True)

    assert result["investigation_summary"]
    assert result["analysis_source"] == "deterministic_fallback"


@patch(
    "app.services.investigation_graph_service.analyze_root_cause_with_llm"
)
@patch(
    "app.services.investigation_graph_service.correlate_incident_deployments"
)
@patch(
    "app.services.investigation_graph_service.analyze_incident_metrics"
)
@patch(
    "app.services.investigation_graph_service.analyze_incident_logs"
)
def test_graph_handles_insufficient_evidence(
    mock_logs,
    mock_metrics,
    mock_deployments,
    mock_llm,
):
    incident_id = uuid4()
    mock_llm.side_effect = Exception("Simulated LLM failure")

    mock_logs.return_value = {
        "risk_level": "LOW",
        "has_critical_logs": False,
        "has_recent_deployment": False,
        "deployment_finding": "No recent deployment detected.",
        "recommendation": "Continue monitoring.",
    }

    mock_metrics.return_value = type(
        "MetricAnalysis",
        (),
        {"service_health": {}},
    )()

    mock_deployments.return_value = {
        "finding": "No successful production deployment was detected."
    }

    result = run_multi_agent_investigation(None, incident_id)

    assert result["root_cause_hypotheses"] == []
    assert "Insufficient evidence" in result["investigation_summary"]
    assert result["analysis_source"] == "deterministic_fallback"

    assert result["evidence_quality"]["completeness_score"] == 1.0
    assert result["evidence_quality"]["relevance_score"] == 0.0
    assert result["evidence_quality"]["quality_score"] == 0.5


@patch(
    "app.services.investigation_graph_service.analyze_root_cause_with_llm"
)
@patch(
    "app.services.investigation_graph_service.correlate_incident_deployments"
)
@patch(
    "app.services.investigation_graph_service.analyze_incident_metrics"
)
@patch(
    "app.services.investigation_graph_service.analyze_incident_logs"
)
def test_multi_agent_investigation_uses_llm(
    mock_logs,
    mock_metrics,
    mock_deployments,
    mock_llm,
):
    incident_id = uuid4()

    mock_logs.return_value = {
        "risk_level": "HIGH",
        "has_critical_logs": True,
        "recommendation": "Investigate critical errors.",
    }

    mock_metrics.return_value = type(
        "MetricAnalysis",
        (),
        {
            "service_health": {
                "payment-service": type(
                    "ServiceHealth",
                    (),
                    {"findings": ["CPU usage is critical: 92%."]},
                )()
            }
        },
    )()

    mock_deployments.return_value = {
        "finding": "A successful production deployment was detected."
    }

    mock_llm.return_value = type(
        "LLMResult",
        (),
        {
            "hypotheses": [
                type(
                    "Hypothesis",
                    (),
                    {
                        "title": "Possible infrastructure resource pressure",
                        "description": "CPU usage is elevated.",
                        "confidence_score": 0.8,
                        "supporting_evidence": [
                            "payment-service: CPU usage is critical: 92%."
                        ],
                        "contradicting_evidence": [],
                    },
                )()
            ],
            "reasoning": "Elevated CPU usage may explain the incident.",
        },
    )()

    result = run_multi_agent_investigation(None, incident_id)

    assert result["analysis_source"] == "llm"
    assert len(result["root_cause_hypotheses"]) == 1
    assert result["root_cause_hypotheses"][0]["title"] == (
        "Possible infrastructure resource pressure"
    )

    assert result["evidence_quality"]["completeness_score"] == 1.0
    assert result["evidence_quality"]["relevance_score"] == 1.0
    assert result["evidence_quality"]["quality_score"] == 0.9


@patch(
    "app.services.investigation_graph_service.analyze_root_cause_with_llm"
)
@patch(
    "app.services.investigation_graph_service.correlate_incident_deployments"
)
@patch(
    "app.services.investigation_graph_service.analyze_incident_metrics"
)
@patch(
    "app.services.investigation_graph_service.analyze_incident_logs"
)
def test_deterministic_fallback_attaches_contradicting_evidence(
    mock_logs,
    mock_metrics,
    mock_deployments,
    mock_llm,
):
    incident_id = uuid4()
    mock_llm.side_effect = Exception("Simulated LLM failure")

    mock_logs.return_value = {
        "risk_level": "HIGH",
        "has_critical_logs": True,
        "recommendation": "Investigate critical errors.",
        "structured_evidence": [
            StructuredEvidence(
                evidence_id=str(uuid4()),
                source_type="log",
                observation="ERROR: Database connection timeout",
                observed_at=datetime.fromisoformat(
                    "2026-12-18T09:00:00+00:00"
                ),
                service_name="payment-service",
                incident_id=str(incident_id),
            )
        ],
    }

    mock_metrics.return_value = type(
        "MetricAnalysis",
        (),
        {
            "service_health": {
                "payment-service": type(
                    "ServiceHealth",
                    (),
                    {"findings": ["error_rate: 0.2 %"]},
                )()
            },
            "structured_evidence": [
                StructuredEvidence(
                    evidence_id=str(uuid4()),
                    source_type="metric",
                    observation="error_rate: 0.2 %",
                    observed_at=datetime.fromisoformat(
                        "2026-12-18T09:00:00+00:00"
                    ),
                    service_name="payment-service",
                    incident_id=str(incident_id),
                )
            ],
        },
    )()

    mock_deployments.return_value = {
        "finding": (
            "No successful production deployment was detected."
        ),
        "incident_id": str(incident_id),
        "service_name": "payment-service",
        "related_deployments": [],
    }

    result = run_multi_agent_investigation(None, incident_id)

    application_hypotheses = [
        item
        for item in result["root_cause_hypotheses"]
        if item["title"] == "Application or dependency failure"
    ]

    assert len(application_hypotheses) == 1

    evaluation = application_hypotheses[0]["evidence_evaluation"]

    assert evaluation["contradiction_score"] > 0
    assert "error_rate: 0.2 %" in evaluation["contradicting_evidence"]