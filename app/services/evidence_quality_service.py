from datetime import datetime, timedelta, timezone

from app.schemas.investigation import EvidenceQualityAssessment


def assess_evidence_quality(
    log_findings: list[str],
    metric_findings: list[str],
    deployment_findings: list[str],
    structured_evidence: list[dict] | None = None,
    incident_created_at: datetime | None = None,
) -> EvidenceQualityAssessment:
    """
    Deterministically assess the quality of collected incident evidence.

    Freshness is measured relative to incident creation time.
    Scores represent evidence coverage and usefulness, not root-cause
    probability.
    """

    sources = {
        "logs": log_findings,
        "metrics": metric_findings,
        "deployments": deployment_findings,
    }

    structured_evidence = structured_evidence or []

    limitations = []
    available_sources = 0
    relevant_sources = 0
    conflict_detected = False

    for source, findings in sources.items():
        if not findings:
            limitations.append(
                f"No evidence was collected from {source}."
            )
            continue

        available_sources += 1

        meaningful_findings = [
            finding.strip()
            for finding in findings
            if finding.strip()
        ]

        if not meaningful_findings:
            limitations.append(
                f"The {source} source returned no meaningful findings."
            )
            continue

        negative_only = all(
            finding.lower().startswith(
                ("no ", "not ", "none ", "without ")
            )
            or "not detected" in finding.lower()
            for finding in meaningful_findings
        )

        if negative_only:
            limitations.append(
                f"The {source} findings contain only negative observations."
            )
        else:
            relevant_sources += 1

    completeness_score = available_sources / len(sources)
    relevance_score = relevant_sources / len(sources)

    # Calculate freshness from actual evidence timestamps.
    freshness_score = 0.5

    if incident_created_at and structured_evidence:
        incident_time = incident_created_at

        if incident_time.tzinfo is None:
            incident_time = incident_time.replace(
                tzinfo=timezone.utc
            )
        else:
            incident_time = incident_time.astimezone(
                timezone.utc
            )

        freshness_window = timedelta(hours=24)
        valid_timestamps = []
        stale_count = 0

        for item in structured_evidence:
            observed_at = item.get("observed_at")

            if not isinstance(observed_at, datetime):
                continue

            if observed_at.tzinfo is None:
                observed_at = observed_at.replace(
                    tzinfo=timezone.utc
                )
            else:
                observed_at = observed_at.astimezone(
                    timezone.utc
                )

            valid_timestamps.append(observed_at)

            time_difference = abs(
                observed_at - incident_time
            )

            if time_difference > freshness_window:
                stale_count += 1

        if valid_timestamps:
            freshness_score = (
                len(valid_timestamps) - stale_count
            ) / len(valid_timestamps)

            if stale_count:
                limitations.append(
                    f"{stale_count} evidence record(s) fall "
                    "outside the 24-hour freshness window."
                )
        else:
            freshness_score = 0.0

            limitations.append(
                "No valid evidence timestamps were available "
                "for freshness assessment."
            )

    elif not structured_evidence:
        # Provisional score for callers without structured evidence.
        freshness_score = 0.5

    else:
        limitations.append(
            "Incident creation time was unavailable; "
            "freshness could not be calculated."
        )

    # Detect conflicting deployment findings.
    all_findings = [
        finding.lower()
        for findings in sources.values()
        for finding in findings
    ]

    positive_deployment = any(
        "successful production deployment was detected" in finding
        and "no successful production deployment was detected"
        not in finding
        for finding in all_findings
    )

    negative_deployment = any(
        "no successful production deployment was detected" in finding
        for finding in all_findings
    )

    if positive_deployment and negative_deployment:
        conflict_detected = True

        limitations.append(
            "Deployment findings contain conflicting observations."
        )

    quality_score = (
        completeness_score * 0.4
        + freshness_score * 0.2
        + relevance_score * 0.4
    )

    if conflict_detected:
        quality_score -= 0.15

    quality_score = max(0.0, min(1.0, quality_score))

    if not limitations:
        limitations.append(
            "No major evidence collection limitations were identified."
        )

    assessment_summary = (
        f"Evidence quality score: {quality_score:.2f}. "
        f"{available_sources} of {len(sources)} evidence sources "
        f"provided findings. "
        f"{len(limitations)} limitation(s) identified."
    )

    return EvidenceQualityAssessment(
        completeness_score=completeness_score,
        freshness_score=freshness_score,
        relevance_score=relevance_score,
        quality_score=quality_score,
        conflict_detected=conflict_detected,
        limitations=limitations,
        assessment_summary=assessment_summary,
    )