from app.services.investigation_evaluation_service import evaluate_investigation


def test_evaluation_reports_grounding_and_source_coverage():
    result = evaluate_investigation({
        "incident_id": "00000000-0000-0000-0000-000000000001",
        "structured_evidence": [
            {"source_type": "log", "observation": "ERROR: payment failed"},
            {"source_type": "metric", "observation": "error_rate: 10 percent"},
            {"source_type": "deployment", "observation": "Deployment v2 in production SUCCESS"},
        ],
        "root_cause_hypotheses": [{
            "confidence_score": 0.8,
            "supporting_evidence": ["ERROR: payment failed"],
            "evidence_evaluation": {
                "supporting_evidence": ["ERROR: payment failed"],
                "contradicting_evidence": ["CPU is healthy"],
                "contradiction_score": 0.33,
            },
        }],
    })
    assert result["evidence_coverage"] == 1.0
    assert result["grounding_ratio"] == 1.0
    assert result["high_confidence_with_contradictions"] == 1


def test_empty_investigation_is_explicitly_flagged():
    result = evaluate_investigation({
        "incident_id": "00000000-0000-0000-0000-000000000001",
        "structured_evidence": [],
        "root_cause_hypotheses": [],
    })
    assert result["hypothesis_count"] == 0
    assert result["evidence_coverage"] == 0.0
    assert any("No root-cause" in note for note in result["evaluation_notes"])
