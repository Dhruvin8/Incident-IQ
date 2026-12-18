
from app.services.hypothesis_evaluation_service import (
    evaluate_hypothesis_evidence,
)


def test_application_hypothesis_uses_error_logs():
    hypothesis = {
        "title": "Application or dependency failure",
        "contradicting_evidence": [],
    }

    evidence = [
        {
            "source_type": "log",
            "observation": "ERROR: Database connection timeout",
        }
    ]

    result = evaluate_hypothesis_evidence(
        hypothesis,
        evidence,
    )

    assert result.support_score > 0
    assert result.relevance_score > 0
    assert "ERROR: Database connection timeout" in (
        result.supporting_evidence
    )


def test_infrastructure_hypothesis_uses_metric_evidence():
    hypothesis = {
        "title": "Infrastructure resource pressure",
        "contradicting_evidence": [],
    }

    evidence = [
        {
            "source_type": "metric",
            "observation": "cpu_usage: 92 %",
        }
    ]

    result = evaluate_hypothesis_evidence(
        hypothesis,
        evidence,
    )

    assert result.support_score > 0
    assert result.relevance_score > 0
    assert "cpu_usage: 92 %" in result.supporting_evidence


def test_deployment_hypothesis_uses_deployment_evidence():
    hypothesis = {
        "title": "Possible deployment-related regression",
        "contradicting_evidence": [],
    }

    evidence = [
        {
            "source_type": "deployment",
            "observation": (
                "Deployment v2.4.0 in production "
                "with status SUCCESS"
            ),
        }
    ]

    result = evaluate_hypothesis_evidence(
        hypothesis,
        evidence,
    )

    assert result.support_score > 0
    assert result.relevance_score > 0
    assert len(result.supporting_evidence) == 1


def test_unknown_hypothesis_category_does_not_assume_support():
    hypothesis = {
        "title": "Unknown root cause",
        "contradicting_evidence": [],
    }

    evidence = [
        {
            "source_type": "log",
            "observation": "ERROR: Request failed",
        }
    ]

    result = evaluate_hypothesis_evidence(
        hypothesis,
        evidence,
    )

    assert result.support_score == 0
    assert result.relevance_score == 0
    assert result.supporting_evidence == []


def test_contradicting_evidence_must_match_structured_evidence():
    observation = "CPU usage is within normal limits"

    hypothesis = {
        "title": "Infrastructure resource pressure",
        "contradicting_evidence": [
            observation,
            "Unverified evidence that does not exist",
        ],
    }

    evidence = [
        {
            "source_type": "metric",
            "observation": observation,
        }
    ]

    result = evaluate_hypothesis_evidence(
        hypothesis,
        evidence,
    )

    assert result.contradicting_evidence == [observation]


def test_healthy_metric_contradicts_infrastructure_hypothesis():
    hypothesis = {
        "title": "Infrastructure resource pressure",
        "contradicting_evidence": [],
    }

    evidence = [
        {
            "source_type": "metric",
            "observation": "cpu_usage: 40 %",
            "service_name": "payment-service",
        }
    ]

    result = evaluate_hypothesis_evidence(hypothesis, evidence)

    assert result.support_score == 0
    assert result.contradiction_score > 0
    assert "cpu_usage: 40 %" in result.contradicting_evidence


def test_duplicate_metric_observations_are_not_double_counted():
    hypothesis = {
        "title": "Infrastructure resource pressure",
        "contradicting_evidence": [],
    }

    evidence = [
        {
            "source_type": "metric",
            "observation": "cpu_usage: 92 %",
            "service_name": "payment-service",
        },
        {
            "source_type": "metric",
            "observation": "cpu_usage: 92 %",
            "service_name": "payment-service",
        },
    ]

    result = evaluate_hypothesis_evidence(hypothesis, evidence)

    assert len(result.supporting_evidence) == 1


def test_healthy_error_rate_does_not_support_application_failure():
    hypothesis = {
        "title": "Application or dependency failure",
        "contradicting_evidence": [],
    }

    evidence = [
        {
            "source_type": "metric",
            "observation": "error_rate: 0.2 %",
            "service_name": "payment-service",
        }
    ]

    result = evaluate_hypothesis_evidence(hypothesis, evidence)

    assert result.support_score == 0
    assert result.contradiction_score > 0


def test_deployment_support_score_is_capped():
    hypothesis = {
        "title": "Possible deployment-related regression",
        "contradicting_evidence": [],
    }

    evidence = [
        {
            "source_type": "deployment",
            "observation": (
                f"Deployment v2.{version} in production "
                "with status SUCCESS"
            ),
            "service_name": "payment-service",
        }
        for version in range(1, 6)
    ]

    result = evaluate_hypothesis_evidence(hypothesis, evidence)

    assert result.support_score <= 0.30
    assert "does not establish causation" in (
        result.evaluation_summary
    )
