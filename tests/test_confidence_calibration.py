from app.services.confidence_calibration_service import (
    calibrate_hypothesis_confidence,
)


def test_high_quality_evidence_preserves_confidence():
    hypotheses = [
        {
            "title": "Infrastructure failure",
            "confidence_score": 0.8,
            "supporting_evidence": ["CPU usage elevated."],
            "contradicting_evidence": [],
        }
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.9},
    )

    assert result[0]["confidence_score"] == 0.8
    assert result[0]["original_confidence_score"] == 0.8
    assert result[0]["confidence_adjustment"] == 0.0


def test_low_quality_evidence_reduces_confidence():
    hypotheses = [
        {
            "title": "Infrastructure failure",
            "confidence_score": 0.8,
            "supporting_evidence": ["CPU usage elevated."],
            "contradicting_evidence": [],
        }
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.3},
    )

    assert result[0]["confidence_score"] == 0.55
    assert result[0]["confidence_adjustment"] == -0.25


def test_contradicting_evidence_reduces_confidence():
    hypotheses = [
        {
            "title": "Infrastructure failure",
            "confidence_score": 0.8,
            "supporting_evidence": ["CPU usage elevated."],
            "contradicting_evidence": [
                "CPU usage remained normal."
            ],
        }
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.9},
    )

    assert result[0]["confidence_score"] == 0.7


def test_confidence_never_goes_below_zero():
    hypotheses = [
        {
            "title": "Infrastructure failure",
            "confidence_score": 0.1,
            "supporting_evidence": [],
            "contradicting_evidence": [
                "Evidence A",
                "Evidence B",
                "Evidence C",
                "Evidence D",
            ],
        }
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.2},
    )

    assert result[0]["confidence_score"] == 0.0


def test_calibrated_hypotheses_are_sorted_by_confidence():
    hypotheses = [
        {
            "title": "Cause A",
            "confidence_score": 0.5,
            "supporting_evidence": [],
            "contradicting_evidence": [],
        },
        {
            "title": "Cause B",
            "confidence_score": 0.9,
            "supporting_evidence": [],
            "contradicting_evidence": [],
        },
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.9},
    )

    assert result[0]["title"] == "Cause B"
    assert result[1]["title"] == "Cause A"
    

def test_contradiction_score_controls_confidence_penalty():
    hypotheses = [
        {
            "title": "Infrastructure failure",
            "confidence_score": 0.8,
            "contradicting_evidence": [],
            "evidence_evaluation": {
                "contradiction_score": 0.5,
            },
        }
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.9},
    )

    assert result[0]["contradiction_penalty"] == 0.15
    assert result[0]["confidence_score"] == 0.65


def test_strong_contradiction_reduces_confidence_more():
    hypotheses = [
        {
            "title": "Weak contradiction",
            "confidence_score": 0.8,
            "evidence_evaluation": {
                "contradiction_score": 0.2,
            },
        },
        {
            "title": "Strong contradiction",
            "confidence_score": 0.8,
            "evidence_evaluation": {
                "contradiction_score": 0.9,
            },
        },
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.9},
    )

    scores = {
        item["title"]: item["confidence_score"]
        for item in result
    }

    assert scores["Weak contradiction"] == 0.74
    assert scores["Strong contradiction"] == 0.53


def test_contradiction_score_is_clamped():
    hypotheses = [
        {
            "title": "Invalid contradiction score",
            "confidence_score": 0.8,
            "evidence_evaluation": {
                "contradiction_score": 2.0,
            },
        }
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.9},
    )

    assert result[0]["contradiction_penalty"] == 0.30
    assert result[0]["confidence_score"] == 0.5

def test_confidence_explanation_contains_penalty_breakdown():
    hypotheses = [
        {
            "title": "Infrastructure failure",
            "confidence_score": 0.8,
            "evidence_evaluation": {
                "contradiction_score": 0.5,
            },
        }
    ]

    result = calibrate_hypothesis_confidence(
        hypotheses,
        {"quality_score": 0.9},
    )

    explanation = result[0]["confidence_explanation"]

    assert explanation["original_confidence"] == 0.8
    assert explanation["quality_penalty"] == 0.0
    assert explanation["contradiction_penalty"] == 0.15
    assert explanation["final_confidence"] == 0.65
    assert "Confidence changed from 0.80 to 0.65" in (
        explanation["explanation"]
    )