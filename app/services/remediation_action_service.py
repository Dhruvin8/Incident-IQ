from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session
from sqlalchemy import func

from app.models.incident import Incident
from app.models.remediation_action import RemediationAction
from app.schemas.remediation_action import RemediationActionCreate, RemediationActionUpdate

_ALLOWED_TRANSITIONS = {
    "PENDING_APPROVAL": {"APPROVED", "REJECTED"},
    "APPROVED": {"IN_PROGRESS"},
    "IN_PROGRESS": {"SUCCEEDED", "FAILED", "INCONCLUSIVE"},
    "REJECTED": set(),
    "SUCCEEDED": set(),
    "FAILED": set(),
    "INCONCLUSIVE": set(),
}


def create_remediation_action(db: Session, payload: RemediationActionCreate) -> RemediationAction | None:
    if db.get(Incident, payload.incident_id) is None:
        return None
    action = RemediationAction(**payload.model_dump())
    try:
        db.add(action)
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


def list_remediation_actions(db: Session, incident_id: UUID) -> list[RemediationAction]:
    return (
        db.query(RemediationAction)
        .filter(RemediationAction.incident_id == incident_id)
        .order_by(RemediationAction.created_at.desc())
        .all()
    )


def update_remediation_action(
    db: Session,
    action_id: UUID,
    payload: RemediationActionUpdate,
) -> RemediationAction | None:
    action = db.get(RemediationAction, action_id)
    if action is None:
        return None

    if payload.status not in _ALLOWED_TRANSITIONS.get(action.status, set()):
        raise ValueError(
            f"Invalid remediation transition: {action.status} -> {payload.status}"
        )

    try:
        action.status = payload.status
        if payload.approved_by:
            action.approved_by = payload.approved_by
        if payload.outcome is not None:
            action.outcome = payload.outcome
        if payload.before_metrics is not None:
            action.before_metrics = payload.before_metrics
        if payload.after_metrics is not None:
            action.after_metrics = payload.after_metrics
        if payload.status in {"SUCCEEDED", "FAILED", "INCONCLUSIVE", "REJECTED"}:
            action.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(action)
        return action
    except Exception:
        db.rollback()
        raise


def get_remediation_outcome_summary(db: Session) -> dict:
    rows = (
        db.query(RemediationAction.category, RemediationAction.status, func.count(RemediationAction.id))
        .group_by(RemediationAction.category, RemediationAction.status)
        .all()
    )
    statuses = {
        "PENDING_APPROVAL": 0, "APPROVED": 0, "REJECTED": 0,
        "IN_PROGRESS": 0, "SUCCEEDED": 0, "FAILED": 0, "INCONCLUSIVE": 0,
    }
    by_category: dict[str, dict[str, int]] = {}
    for category, status, count in rows:
        statuses[status] = statuses.get(status, 0) + count
        by_category.setdefault(category, {})[status] = count
    total = sum(statuses.values())
    completed = statuses["SUCCEEDED"] + statuses["FAILED"] + statuses["INCONCLUSIVE"]
    success_rate = statuses["SUCCEEDED"] / completed if completed else 0.0
    return {
        "total_actions": total,
        "pending_approval": statuses["PENDING_APPROVAL"],
        "approved": statuses["APPROVED"],
        "in_progress": statuses["IN_PROGRESS"],
        "succeeded": statuses["SUCCEEDED"],
        "failed": statuses["FAILED"],
        "inconclusive": statuses["INCONCLUSIVE"],
        "rejected": statuses["REJECTED"],
        "completed_actions": completed,
        "success_rate": round(success_rate, 3),
        "by_category": by_category,
        "note": "Descriptive historical outcomes only; not a causal estimate or an automated policy for future production changes.",
    }
