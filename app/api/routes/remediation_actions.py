from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.remediation_action import (
    RemediationActionCreate,
    RemediationActionResponse,
    RemediationActionUpdate,
    RemediationOutcomeSummary,
)
from app.services.remediation_action_service import (
    create_remediation_action,
    list_remediation_actions,
    update_remediation_action,
    get_remediation_outcome_summary,
)

router = APIRouter(prefix="/api/v1/remediation-actions", tags=["Remediation Workflow"])


@router.post("/", response_model=RemediationActionResponse, status_code=201)
def create_action(payload: RemediationActionCreate, db: Session = Depends(get_db)):
    action = create_remediation_action(db, payload)
    if action is None:
        raise HTTPException(status_code=404, detail="Incident not found")
    return action


@router.get("/incident/{incident_id}", response_model=list[RemediationActionResponse])
def get_actions(incident_id: UUID, db: Session = Depends(get_db)):
    return list_remediation_actions(db, incident_id)


@router.patch("/{action_id}", response_model=RemediationActionResponse)
def update_action(
    action_id: UUID,
    payload: RemediationActionUpdate,
    db: Session = Depends(get_db),
):
    try:
        action = update_remediation_action(db, action_id, payload)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if action is None:
        raise HTTPException(status_code=404, detail="Remediation action not found")
    return action


@router.get("/analytics", response_model=RemediationOutcomeSummary)
def get_remediation_analytics(db: Session = Depends(get_db)):
    return get_remediation_outcome_summary(db)
