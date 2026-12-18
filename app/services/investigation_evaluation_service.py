from uuid import UUID


def evaluate_investigation(investigation: dict) -> dict:
    """Evaluate evidence traceability and process signals, not real-world RCA accuracy."""
    hypotheses = investigation.get("root_cause_hypotheses", [])
    structured = investigation.get("structured_evidence", [])
    available = {item.get("observation", "") for item in structured}
    sources = {item.get("source_type") for item in structured}

    supporting_total = 0
    grounded_total = 0
    contradiction_aware = 0
    high_confidence_conflicts = 0
    confidence_values = []

    for hypothesis in hypotheses:
        evaluation = hypothesis.get("evidence_evaluation", {})
        supporting = evaluation.get("supporting_evidence", hypothesis.get("supporting_evidence", []))
        contradicting = evaluation.get("contradicting_evidence", hypothesis.get("contradicting_evidence", []))
        supporting_total += len(supporting)
        grounded_total += sum(1 for item in supporting if item in available)
        if evaluation.get("contradiction_score", 0) > 0 or contradicting:
            contradiction_aware += 1
        confidence = float(hypothesis.get("confidence_score", 0.0))
        confidence_values.append(confidence)
        if confidence >= 0.70 and (evaluation.get("contradiction_score", 0) >= 0.30 or contradicting):
            high_confidence_conflicts += 1

    count = len(hypotheses)
    coverage = len(sources.intersection({"log", "metric", "deployment"})) / 3
    grounding = grounded_total / supporting_total if supporting_total else 1.0
    awareness = contradiction_aware / count if count else 1.0
    average_confidence = sum(confidence_values) / len(confidence_values) if confidence_values else 0.0

    notes = []
    if not count:
        notes.append("No root-cause hypotheses were produced.")
    if coverage < 1:
        notes.append("Not all three evidence source types contributed structured observations.")
    if grounding < 1:
        notes.append("Some supporting evidence strings could not be matched to collected structured evidence.")
    if high_confidence_conflicts:
        notes.append("Review high-confidence hypotheses that also contain contradictory evidence.")
    if not notes:
        notes.append("Evidence references are traceable and no high-confidence contradiction warning was detected.")

    return {
        "incident_id": investigation["incident_id"],
        "hypothesis_count": count,
        "evidence_coverage": round(coverage, 3),
        "grounding_ratio": round(grounding, 3),
        "contradiction_awareness": round(awareness, 3),
        "average_confidence": round(average_confidence, 3),
        "high_confidence_with_contradictions": high_confidence_conflicts,
        "evaluation_notes": notes,
        "evaluation_scope": "Process and evidence-traceability checks only; not ground-truth root-cause accuracy or statistical calibration.",
    }
