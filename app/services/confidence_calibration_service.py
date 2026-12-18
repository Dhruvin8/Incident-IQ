
def calibrate_hypothesis_confidence(
    hypotheses: list[dict],
    evidence_quality: dict,
) -> list[dict]:
    """
    Adjust hypothesis confidence using evidence quality
    and hypothesis-specific contradiction scores.

    This is a deterministic heuristic, not a probability model.
    """

    quality_score = evidence_quality.get("quality_score", 0.0)

    if quality_score >= 0.80:
        quality_penalty = 0.0
    elif quality_score >= 0.60:
        quality_penalty = 0.05
    elif quality_score >= 0.40:
        quality_penalty = 0.15
    else:
        quality_penalty = 0.25

    calibrated_hypotheses = []

    for hypothesis in hypotheses:
        calibrated = hypothesis.copy()

        original_confidence = calibrated.get(
            "confidence_score",
            0.0,
        )

        evaluation = calibrated.get("evidence_evaluation")

        if evaluation is not None:
            contradiction_score = evaluation.get(
                "contradiction_score",
                0.0,
            )

            contradiction_score = max(
                0.0,
                min(1.0, contradiction_score),
            )

            contradiction_penalty = round(
                contradiction_score * 0.30,
                2,
            )
        else:
            contradicting_evidence = calibrated.get(
                "contradicting_evidence",
                [],
            )

            contradiction_penalty = min(
                len(contradicting_evidence) * 0.10,
                0.30,
            )

        calibrated_confidence = (
            original_confidence
            - quality_penalty
            - contradiction_penalty
        )

        calibrated["confidence_score"] = round(
            max(0.0, min(1.0, calibrated_confidence)),
            2,
        )

        calibrated["original_confidence_score"] = (
            original_confidence
        )

        calibrated["confidence_adjustment"] = round(
            calibrated["confidence_score"] - original_confidence,
            2,
        )

        calibrated["quality_penalty"] = quality_penalty
        calibrated["contradiction_penalty"] = (
            contradiction_penalty
        )
        calibrated["confidence_explanation"] = {
            "original_confidence": original_confidence,
            "quality_penalty": quality_penalty,
            "contradiction_penalty": contradiction_penalty,
            "final_confidence": calibrated["confidence_score"],
            "explanation": (
                f"Confidence changed from {original_confidence:.2f} "
                f"to {calibrated['confidence_score']:.2f}. "
                f"Evidence quality penalty: {quality_penalty:.2f}. "
                f"Contradiction penalty: "
                f"{contradiction_penalty:.2f}."
            ),
        }
        calibrated_hypotheses.append(calibrated)

    calibrated_hypotheses.sort(
        key=lambda item: item["confidence_score"],
        reverse=True,
    )

    return calibrated_hypotheses
