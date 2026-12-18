
from app.schemas.investigation import (
    HypothesisRemediation,
    RemediationAnalysisResponse,
    RemediationRecommendation,
)

CONFIDENCE_THRESHOLD = 0.50
RELEVANCE_THRESHOLD = 0.30


def _build_recommendations(
    hypothesis: dict,
    evidence_quality: dict,
) -> HypothesisRemediation:

    evaluation = hypothesis.get("evidence_evaluation", {})

    category = _identify_category(
        hypothesis.get("title", "")
    )

    supporting = evaluation.get("supporting_evidence", [])
    contradicting = evaluation.get("contradicting_evidence", [])
    missing = evaluation.get("missing_evidence", [])

    confidence = hypothesis.get("confidence_score", 0.0)
    relevance = evaluation.get("relevance_score", 0.0)
    support = evaluation.get("support_score", 0.0)
    contradiction = evaluation.get("contradiction_score", 0.0)

    quality = evidence_quality.get("quality_score", 0.0)

    limitations = list(missing)

    limitations.append(
        "This recommendation is based on deterministic evidence heuristics "
        "and does not establish a confirmed root cause."
    )

    if contradicting:
        limitations.append(
            "Contradicting evidence was detected and must be reviewed."
        )

    if quality < 0.60:
        limitations.append(
            "Overall evidence quality is insufficient for confident remediation."
        )

    recommendations = []

    if (
        confidence < CONFIDENCE_THRESHOLD
        or relevance < RELEVANCE_THRESHOLD
        or support == 0
        or quality < 0.40
        or contradiction >= 0.30
    ):
        recommendations.append(
            RemediationRecommendation(
                action=(
                    "Collect additional logs, metrics, and service "
                    "health information before selecting a remediation."
                ),
                category="general",
                priority="LOW",
                rationale=(
                    "Available evidence does not sufficiently support "
                    "a specific remediation action."
                ),
                supporting_evidence=supporting,
                limitations=limitations,
            )
        )

    elif category == "infrastructure":
        recommendations.append(
            RemediationRecommendation(
                action=(
                    "Inspect affected service resource utilization, "
                    "capacity, and infrastructure trends."
                ),
                category="infrastructure",
                priority="HIGH" if support >= 0.60 else "MEDIUM",
                rationale=(
                    "Infrastructure metrics indicate degraded or "
                    "critical resource conditions."
                ),
                supporting_evidence=supporting,
                limitations=limitations,
            )
        )

    elif category == "application":
        recommendations.append(
            RemediationRecommendation(
                action=(
                    "Inspect application error traces and verify "
                    "the health of downstream dependencies."
                ),
                category="application",
                priority="HIGH" if support >= 0.60 else "MEDIUM",
                rationale=(
                    "Application logs or error-rate metrics support "
                    "investigating an application or dependency failure."
                ),
                supporting_evidence=supporting,
                limitations=limitations,
            )
        )

    elif category == "deployment":
        recommendations.append(
            RemediationRecommendation(
                action=(
                    "Compare application health before and after "
                    "the recent production deployment."
                ),
                category="deployment",
                priority="MEDIUM",
                rationale=(
                    "A successful production deployment was detected. "
                    "This establishes temporal correlation, not causation."
                ),
                supporting_evidence=supporting,
                limitations=limitations + [
                    "Deployment causality has not been established."
                ],
            )
        )

    else:
        recommendations.append(
            RemediationRecommendation(
                action=(
                    "Perform additional investigation before "
                    "selecting a remediation action."
                ),
                category="general",
                priority="LOW",
                rationale="The hypothesis category is not recognized.",
                supporting_evidence=supporting,
                limitations=limitations,
            )
        )

    return HypothesisRemediation(
        hypothesis_title=hypothesis.get("title", "Unknown hypothesis"),
        confidence_score=confidence,
        recommendations=recommendations,
    )


def _identify_category(title: str) -> str | None:
    normalized = title.lower()

    if any(
        word in normalized
        for word in ("infrastructure", "resource pressure")
    ):
        return "infrastructure"

    if any(
        word in normalized
        for word in ("application", "dependency")
    ):
        return "application"

    if any(
        word in normalized
        for word in ("deployment", "regression")
    ):
        return "deployment"

    return None


def generate_remediation_recommendations(
    investigation: dict,
) -> RemediationAnalysisResponse:

    hypotheses = investigation.get(
        "root_cause_hypotheses",
        [],
    )

    evidence_quality = investigation.get(
        "evidence_quality",
        {},
    )

    recommendations = [
        _build_recommendations(
            hypothesis=hypothesis,
            evidence_quality=evidence_quality,
        )
        for hypothesis in hypotheses
    ]

    if not recommendations:
        summary = (
            "No root-cause hypotheses were available. "
            "Collect additional evidence before remediation."
        )
    else:
        summary = (
            f"Generated remediation guidance for "
            f"{len(recommendations)} root-cause hypothesis(es). "
            "All recommendations are advisory and require "
            "human review before consequential actions."
        )

    return RemediationAnalysisResponse(
        incident_id=investigation["incident_id"],
        recommendations=recommendations,
        analysis_summary=summary,
    )
