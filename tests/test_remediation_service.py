
from app.services.remediation_service import (
    generate_remediation_recommendations,
)


def _build_investigation(
    hypotheses,
    quality=0.90,
):
    return {
        "incident_id": "223555bc-5068-4843-b8ba-7a86dbc0d7d9",
        "root_cause_hypotheses": hypotheses,
        "evidence_quality": {
            "quality_score": quality,
        },
    }


def _build_hypothesis(
    title,
    confidence=0.80,
    relevance=0.90,
    support=0.80,
    contradiction=0.0,
    supporting=None,
    contradicting=None,
    missing=None,
):
    return {
        "title": title,
        "confidence_score": confidence,
        "evidence_evaluation": {
            "relevance_score": relevance,
            "support_score": support,
            "contradiction_score": contradiction,
            "supporting_evidence": supporting or ["Supporting evidence"],
            "contradicting_evidence": contradicting or [],
            "missing_evidence": missing or [],
        },
    }


def test_infrastructure_recommendation_uses_supporting_evidence():
    hypothesis = _build_hypothesis(
        "Infrastructure resource pressure",
        supporting=["cpu_usage: 95 percent"],
    )

    result = generate_remediation_recommendations(
        _build_investigation([hypothesis])
    )

    recommendation = result.recommendations[0].recommendations[0]

    assert recommendation.category == "infrastructure"
    assert recommendation.priority == "HIGH"
    assert "cpu_usage: 95 percent" in recommendation.supporting_evidence
    assert recommendation.requires_approval is True


def test_application_recommendation_uses_error_evidence():
    hypothesis = _build_hypothesis(
        "Application or dependency failure",
        supporting=["CRITICAL: Payment processing unavailable"],
    )

    result = generate_remediation_recommendations(
        _build_investigation([hypothesis])
    )

    recommendation = result.recommendations[0].recommendations[0]

    assert recommendation.category == "application"
    assert recommendation.priority == "HIGH"


def test_deployment_recommendation_does_not_assume_causation():
    hypothesis = _build_hypothesis(
        "Possible deployment-related regression",
        confidence=0.80,
        support=0.30,
        supporting=["Deployment v2.4.0 succeeded"],
    )

    result = generate_remediation_recommendations(
        _build_investigation([hypothesis])
    )

    recommendation = result.recommendations[0].recommendations[0]

    assert recommendation.category == "deployment"
    assert "Compare application health" in recommendation.action
    assert "Deployment causality has not been established." in (
        recommendation.limitations
    )


def test_low_confidence_produces_general_recommendation():
    hypothesis = _build_hypothesis(
        "Infrastructure resource pressure",
        confidence=0.30,
    )

    result = generate_remediation_recommendations(
        _build_investigation([hypothesis])
    )

    recommendation = result.recommendations[0].recommendations[0]

    assert recommendation.category == "general"
    assert recommendation.priority == "LOW"


def test_low_evidence_quality_produces_general_recommendation():
    hypothesis = _build_hypothesis(
        "Infrastructure resource pressure",
    )

    result = generate_remediation_recommendations(
        _build_investigation([hypothesis], quality=0.30)
    )

    recommendation = result.recommendations[0].recommendations[0]

    assert recommendation.category == "general"
    assert recommendation.priority == "LOW"


def test_contradictory_evidence_produces_general_recommendation():
    hypothesis = _build_hypothesis(
        "Infrastructure resource pressure",
        contradiction=0.40,
        contradicting=["CPU utilization is healthy"],
    )

    result = generate_remediation_recommendations(
        _build_investigation([hypothesis])
    )

    recommendation = result.recommendations[0].recommendations[0]

    assert recommendation.category == "general"
    assert recommendation.priority == "LOW"


def test_recommendations_include_heuristic_limitation():
    hypothesis = _build_hypothesis(
        "Infrastructure resource pressure",
    )

    result = generate_remediation_recommendations(
        _build_investigation([hypothesis])
    )

    recommendation = result.recommendations[0].recommendations[0]

    assert any(
        "deterministic evidence heuristics" in limitation
        for limitation in recommendation.limitations
    )


def test_empty_hypotheses_return_empty_recommendations():
    result = generate_remediation_recommendations(
        _build_investigation([])
    )

    assert result.recommendations == []
    assert "No root-cause hypotheses" in result.analysis_summary
