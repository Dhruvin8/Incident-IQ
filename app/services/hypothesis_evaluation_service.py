
import re
from datetime import datetime

from app.schemas.investigation import HypothesisEvidenceEvaluation
from app.services.metric_analysis_service import (
    THRESHOLDS,
    assess_metric,
    normalize_metric_unit,
)


HYPOTHESIS_RULES = {
    "infrastructure": {
        "missing": [
            "Historical infrastructure metrics for comparison.",
            "Service-level resource utilization trends.",
        ],
    },
    "application": {
        "missing": [
            "Application error stack traces.",
            "Dependency and downstream service health.",
        ],
    },
    "deployment": {
        "missing": [
            "Application health before and after deployment.",
            "Deployment change details and rollback comparison.",
        ],
    },
}


def identify_hypothesis_category(title: str) -> str | None:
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


def parse_metric_observation(
    observation: str,
) -> tuple[str, float, str] | None:
    match = re.match(
        r"^\s*([a-zA-Z_]+)\s*:\s*"
        r"([-+]?\d*\.?\d+)\s*([a-zA-Z%]+)\s*$",
        observation,
    )

    if not match:
        return None

    metric_name = match.group(1)
    value = float(match.group(2))
    unit = match.group(3)

    return metric_name, value, unit


def get_latest_metric_evidence(
    evidence: list[dict],
) -> list[dict]:
    latest = {}

    for item in evidence:
        if item.get("source_type") != "metric":
            continue

        parsed = parse_metric_observation(
            item.get("observation", "")
        )

        if parsed is None:
            continue

        metric_name, _, _ = parsed

        key = (
            item.get("service_name"),
            metric_name,
        )

        observed_at = item.get("observed_at")

        if isinstance(observed_at, str):
            try:
                observed_at = datetime.fromisoformat(
                    observed_at.replace("Z", "+00:00")
                )
            except ValueError:
                observed_at = None

        if key not in latest:
            latest[key] = item
            continue

        previous = latest[key].get("observed_at")

        if isinstance(previous, str):
            try:
                previous = datetime.fromisoformat(
                    previous.replace("Z", "+00:00")
                )
            except ValueError:
                previous = None

        if observed_at is not None and (
            previous is None or observed_at > previous
        ):
            latest[key] = item

    return list(latest.values())


def evaluate_hypothesis_evidence(
    hypothesis: dict,
    structured_evidence: list[dict],
) -> HypothesisEvidenceEvaluation:

    category = identify_hypothesis_category(
        hypothesis.get("title", "")
    )

    if category is None:
        return HypothesisEvidenceEvaluation(
            relevance_score=0.0,
            support_score=0.0,
            contradiction_score=0.0,
            supporting_evidence=[],
            contradicting_evidence=[],
            missing_evidence=[
                "More specific hypothesis classification is required."
            ],
            evaluation_summary=(
                "The hypothesis category could not be identified. "
                "No evidence match was assumed."
            ),
        )

    supporting = []
    contradicting = []
    relevant_count = 0

    if category == "infrastructure":
        metrics = get_latest_metric_evidence(
            structured_evidence
        )

        for item in metrics:
            observation = item.get("observation", "")

            parsed = parse_metric_observation(observation)

            if parsed is None:
                continue

            metric_name, value, unit = parsed

            if metric_name not in THRESHOLDS:
                continue

            expected_unit = THRESHOLDS[metric_name][2]

            if normalize_metric_unit(unit) != normalize_metric_unit(
                expected_unit
            ):
                continue

            health, _ = assess_metric(metric_name, value)

            relevant_count += 1

            if health in ("DEGRADED", "CRITICAL"):
                supporting.append(observation)

            elif health == "HEALTHY":
                contradicting.append(observation)

    elif category == "application":
        for item in structured_evidence:
            source = item.get("source_type")
            observation = item.get("observation", "")

            if source == "log":
                severity = observation.split(":", 1)[0].strip().upper()

                if severity not in ("ERROR", "CRITICAL"):
                    continue

                relevant_count += 1
                supporting.append(observation)

            elif source == "metric":
                parsed = parse_metric_observation(observation)

                if parsed is None:
                    continue

                metric_name, value, unit = parsed

                if metric_name != "error_rate":
                    continue

                expected_unit = THRESHOLDS["error_rate"][2]

                if normalize_metric_unit(unit) != normalize_metric_unit(
                    expected_unit
                ):
                    continue

                health, _ = assess_metric(metric_name, value)

                relevant_count += 1

                if health in ("DEGRADED", "CRITICAL"):
                    supporting.append(observation)

                elif health == "HEALTHY":
                    contradicting.append(observation)

    elif category == "deployment":
        unique_deployments = {}

        for item in structured_evidence:
            if item.get("source_type") != "deployment":
                continue

            observation = item.get("observation", "")

            normalized = observation.lower()

            if "production" not in normalized:
                continue

            if "success" not in normalized:
                continue

            version_match = re.search(
                r"deployment\s+(\S+)",
                observation,
                re.IGNORECASE,
            )

            version = (
                version_match.group(1)
                if version_match
                else observation
            )

            key = (
                item.get("service_name"),
                version,
            )

            unique_deployments[key] = observation

        supporting = list(unique_deployments.values())
        relevant_count = len(supporting)

    available_observations = {
        item.get("observation", "")
        for item in structured_evidence
    }

    for item in hypothesis.get("contradicting_evidence", []):
        if (
            item in available_observations
            and item not in contradicting
        ):
            contradicting.append(item)

    relevance_score = min(
        relevant_count / 3,
        1.0,
    )

    support_score = min(
        len(supporting) / 3,
        1.0,
    )

    contradiction_score = min(
        len(contradicting) / 3,
        1.0,
    )

    if category == "deployment":
        # Deployment timing is contextual evidence,
        # not proof that the deployment caused the incident.
        support_score = min(support_score, 0.30)

    missing_evidence = (
        HYPOTHESIS_RULES[category]["missing"]
        if relevant_count == 0
        else []
    )

    summary = (
        f"Evaluated {category} hypothesis: "
        f"{len(supporting)} supporting observation(s), "
        f"{len(contradicting)} contradicting observation(s)."
    )

    if category == "deployment" and supporting:
        summary += (
            " Deployment timing indicates temporal correlation "
            "only and does not establish causation."
        )

    return HypothesisEvidenceEvaluation(
        relevance_score=round(relevance_score, 2),
        support_score=round(support_score, 2),
        contradiction_score=round(contradiction_score, 2),
        supporting_evidence=supporting,
        contradicting_evidence=contradicting,
        missing_evidence=missing_evidence,
        evaluation_summary=summary,
    )
