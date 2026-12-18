from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.incident import Incident
from app.schemas.incident import IncidentSeverity, IncidentStatus
from app.schemas.remediation_action import RemediationActionCreate, RemediationActionUpdate
from app.services.remediation_action_service import (
    create_remediation_action,
    update_remediation_action,
)


def _session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return sessionmaker(bind=engine)()


def _incident(db):
    incident = Incident(
        title="Payment service failing",
        description="Payment requests return errors.",
        service_name="payment-service",
        severity=IncidentSeverity.P1,
        status=IncidentStatus.OPEN,
    )
    db.add(incident)
    db.commit()
    db.refresh(incident)
    return incident


def test_remediation_action_requires_approval_and_tracks_outcome():
    db = _session()
    try:
        incident = _incident(db)
        action = create_remediation_action(db, RemediationActionCreate(
            incident_id=incident.id,
            hypothesis_title="Application failure",
            action="Inspect application traces and dependencies.",
            category="application",
            priority="HIGH",
            rationale="Error logs indicate application failures.",
        ))
        assert action.status == "PENDING_APPROVAL"

        action = update_remediation_action(db, action.id, RemediationActionUpdate(
            status="APPROVED", approved_by="on-call-engineer"
        ))
        assert action.status == "APPROVED"
        assert action.approved_by == "on-call-engineer"

        action = update_remediation_action(db, action.id, RemediationActionUpdate(
            status="IN_PROGRESS"
        ))
        assert action.status == "IN_PROGRESS"

        action = update_remediation_action(db, action.id, RemediationActionUpdate(
            status="SUCCEEDED",
            outcome="Error rate returned to baseline after the approved change.",
            before_metrics={"error_rate": 12.0},
            after_metrics={"error_rate": 0.5},
        ))
        assert action.status == "SUCCEEDED"
        assert action.before_metrics["error_rate"] == 12.0
        assert action.after_metrics["error_rate"] == 0.5
        assert action.completed_at is not None
    finally:
        db.close()


def test_invalid_remediation_transition_is_rejected():
    db = _session()
    try:
        incident = _incident(db)
        action = create_remediation_action(db, RemediationActionCreate(
            incident_id=incident.id,
            hypothesis_title="Infrastructure pressure",
            action="Inspect resource utilization.",
            category="infrastructure",
            priority="MEDIUM",
            rationale="Resource metrics are elevated.",
        ))
        try:
            update_remediation_action(db, action.id, RemediationActionUpdate(status="IN_PROGRESS"))
        except ValueError as exc:
            assert "Invalid remediation transition" in str(exc)
        else:
            raise AssertionError("Invalid transition should have failed")
    finally:
        db.close()


def test_remediation_analytics_summarizes_recorded_outcomes():
    from app.services.remediation_action_service import get_remediation_outcome_summary

    db = _session()
    try:
        incident = _incident(db)
        action = create_remediation_action(db, RemediationActionCreate(
            incident_id=incident.id,
            hypothesis_title="Application failure",
            action="Inspect application traces.",
            category="application",
            priority="HIGH",
            rationale="Application errors were observed.",
        ))
        update_remediation_action(db, action.id, RemediationActionUpdate(
            status="APPROVED", approved_by="operator"
        ))
        update_remediation_action(db, action.id, RemediationActionUpdate(status="IN_PROGRESS"))
        update_remediation_action(db, action.id, RemediationActionUpdate(
            status="SUCCEEDED", outcome="The service recovered."
        ))

        summary = get_remediation_outcome_summary(db)
        assert summary["total_actions"] == 1
        assert summary["succeeded"] == 1
        assert summary["success_rate"] == 1.0
        assert summary["by_category"]["application"]["SUCCEEDED"] == 1
    finally:
        db.close()
