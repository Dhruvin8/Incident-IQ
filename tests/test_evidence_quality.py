from app.services.evidence_quality_service import (
    assess_evidence_quality,
)

from datetime import datetime, timedelta, timezone

def test_all_negative_evidence():
    result = assess_evidence_quality(
        log_findings=["No elevated log risk detected."],
        metric_findings=[
            "No degraded infrastructure metrics detected."
        ],
        deployment_findings=[
            "No successful production deployment was detected."
        ],
    )

    assert result.completeness_score == 1.0
    assert result.relevance_score == 0.0
    assert result.freshness_score == 0.5
    assert result.quality_score == 0.5
    assert result.conflict_detected is False
    assert len(result.limitations) == 3


def test_positive_evidence_from_all_sources():
    result = assess_evidence_quality(
        log_findings=["Critical application errors detected."],
        metric_findings=["CPU usage is critical: 92%."],
        deployment_findings=[
            "A successful production deployment was detected."
        ],
    )

    assert result.completeness_score == 1.0
    assert result.relevance_score == 1.0
    assert result.quality_score == 0.9
    assert result.conflict_detected is False


def test_missing_evidence_sources():
    result = assess_evidence_quality(
        log_findings=["Critical application errors detected."],
        metric_findings=[],
        deployment_findings=[],
    )

    assert result.completeness_score == 1 / 3
    assert result.relevance_score == 1 / 3
    assert result.quality_score < 0.5
    assert len(result.limitations) == 2


def test_conflicting_deployment_evidence():
    result = assess_evidence_quality(
        log_findings=["Critical application errors detected."],
        metric_findings=["CPU usage is critical: 92%."],
        deployment_findings=[
            "A successful production deployment was detected.",
            "No successful production deployment was detected.",
        ],
    )

    assert result.conflict_detected is True
    assert result.quality_score == 0.75
    assert any(
        "conflicting observations" in limitation
        for limitation in result.limitations
    )

def test_fresh_structured_evidence():
    incident_time = datetime.now(timezone.utc)

    evidence = [
        {
            "evidence_id": "log-1",
            "source_type": "log",
            "observation": "Critical application errors detected.",
            "observed_at": incident_time - timedelta(hours=2),
            "service_name": "payment-service",
            "incident_id": "incident-1",
        }
    ]

    result = assess_evidence_quality(
        log_findings=["Critical application errors detected."],
        metric_findings=[],
        deployment_findings=[],
        structured_evidence=evidence,
        incident_created_at=incident_time,
    )

    assert result.freshness_score == 1.0


def test_stale_structured_evidence():
    incident_time = datetime.now(timezone.utc)

    evidence = [
        {
            "evidence_id": "log-2",
            "source_type": "log",
            "observation": "Critical application errors detected.",
            "observed_at": incident_time - timedelta(hours=48),
            "service_name": "payment-service",
            "incident_id": "incident-1",
        }
    ]

    result = assess_evidence_quality(
        log_findings=["Critical application errors detected."],
        metric_findings=[],
        deployment_findings=[],
        structured_evidence=evidence,
        incident_created_at=incident_time,
    )

    assert result.freshness_score == 0.0
    
def test_fresh_evidence_gets_full_freshness_score():
    incident_time = datetime.now(timezone.utc)

    structured_evidence = [
        {
            "observed_at": incident_time - timedelta(hours=1)
        },
        {
            "observed_at": incident_time + timedelta(minutes=2)
        },
    ]

    assessment = assess_evidence_quality(
        log_findings=["Critical application error detected."],
        metric_findings=["CPU usage elevated."],
        deployment_findings=["Successful deployment detected."],
        structured_evidence=structured_evidence,
        incident_created_at=incident_time,
    )

    assert assessment.freshness_score == 1.0


def test_stale_evidence_reduces_freshness_score():
    incident_time = datetime.now(timezone.utc)

    structured_evidence = [
        {
            "observed_at": incident_time - timedelta(hours=1)
        },
        {
            "observed_at": incident_time - timedelta(hours=30)
        },
    ]

    assessment = assess_evidence_quality(
        log_findings=["Critical application error detected."],
        metric_findings=["CPU usage elevated."],
        deployment_findings=["Successful deployment detected."],
        structured_evidence=structured_evidence,
        incident_created_at=incident_time,
    )

    assert assessment.freshness_score == 0.5
    assert any(
        "outside the 24-hour freshness window" in limitation
        for limitation in assessment.limitations
    )