import pytest

from app.schemas.investigation import (
    LLMRootCauseAnalysis,
    LLMRootCauseHypothesis,
)
from app.services.llm_root_cause_service import (
    validate_evidence_provenance,
)


def test_valid_evidence_is_accepted():
    available_evidence = [
        "Payment service returned HTTP 500 errors.",
        "CPU usage reached 92%.",
    ]

    result = LLMRootCauseAnalysis(
        most_likely_cause="Infrastructure pressure",
        confidence_score=0.8,
        hypotheses=[
            LLMRootCauseHypothesis(
                title="High CPU usage",
                description="CPU usage is elevated.",
                confidence_score=0.8,
                supporting_evidence=[
                    "CPU usage reached 92%."
                ],
                contradicting_evidence=[],
            )
        ],
        evidence_summary=[
            "Payment service returned HTTP 500 errors."
        ],
        reasoning="High CPU usage may contribute to service degradation.",
    )

    validate_evidence_provenance(
        result,
        available_evidence,
    )


def test_unsupported_evidence_is_rejected():
    available_evidence = [
        "Payment service returned HTTP 500 errors.",
    ]

    result = LLMRootCauseAnalysis(
        most_likely_cause="Database failure",
        confidence_score=0.8,
        hypotheses=[
            LLMRootCauseHypothesis(
                title="Database failure",
                description="Possible database issue.",
                confidence_score=0.8,
                supporting_evidence=[
                    "Database connection pool was exhausted."
                ],
                contradicting_evidence=[],
            )
        ],
        evidence_summary=[],
        reasoning="Possible database failure.",
    )

    with pytest.raises(
        ValueError,
        match="unsupported evidence",
    ):
        validate_evidence_provenance(
            result,
            available_evidence,
        )


def test_confidence_score_must_be_between_zero_and_one():
    with pytest.raises(ValueError):
        LLMRootCauseAnalysis(
            most_likely_cause="Database failure",
            confidence_score=1.5,
            hypotheses=[],
            evidence_summary=[],
            reasoning="Test reasoning.",
        )

def test_negative_evidence_cannot_support_hypothesis():
    from app.services.llm_root_cause_service import (
        validate_evidence_provenance,
    )
    from app.schemas.investigation import (
        LLMRootCauseAnalysis,
    )

    result = LLMRootCauseAnalysis(
        most_likely_cause="Configuration change",
        confidence_score=0.5,
        hypotheses=[
            {
                "title": "Configuration change",
                "description": "Possible configuration issue.",
                "confidence_score": 0.5,
                "supporting_evidence": [
                    "No successful production deployment was detected."
                ],
                "contradicting_evidence": [],
            }
        ],
        evidence_summary=[
            "No successful production deployment was detected."
        ],
        reasoning="Insufficient evidence.",
    )

    try:
        validate_evidence_provenance(
            result,
            ["No successful production deployment was detected."],
        )
        assert False, "Expected negative evidence to be rejected"
    except ValueError as exc:
        assert "Negative evidence" in str(exc)


def test_hypothesis_without_supporting_evidence_is_rejected():
    from app.services.llm_root_cause_service import (
        validate_evidence_provenance,
    )
    from app.schemas.investigation import (
        LLMRootCauseAnalysis,
    )

    result = LLMRootCauseAnalysis(
        most_likely_cause="Unknown",
        confidence_score=0.1,
        hypotheses=[
            {
                "title": "Possible database failure",
                "description": "Database failure is suspected.",
                "confidence_score": 0.1,
                "supporting_evidence": [],
                "contradicting_evidence": [],
            }
        ],
        evidence_summary=[],
        reasoning="Insufficient evidence.",
    )

    try:
        validate_evidence_provenance(result, [])
        assert False, "Expected unsupported hypothesis to be rejected"
    except ValueError as exc:
        assert "no supporting evidence" in str(exc)
        
def test_empty_hypotheses_are_allowed_when_evidence_is_insufficient():
    from app.services.llm_root_cause_service import (
        validate_evidence_provenance,
    )
    from app.schemas.investigation import (
        LLMRootCauseAnalysis,
    )

    result = LLMRootCauseAnalysis(
        most_likely_cause="",
        confidence_score=0.0,
        hypotheses=[],
        evidence_summary=[
            "No elevated log risk detected.",
            "No degraded infrastructure metrics detected.",
        ],
        reasoning="Available evidence is insufficient to identify a root cause.",
    )

    validate_evidence_provenance(
        result,
        [
            "No elevated log risk detected.",
            "No degraded infrastructure metrics detected.",
        ],
    )