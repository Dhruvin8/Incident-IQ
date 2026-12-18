
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.deployment_correlation import (
    DeploymentCorrelationResponse,
)
from app.services.deployment_correlation_service import (
    correlate_incident_deployments,
)


router = APIRouter(
    prefix="/api/v1/deployment-correlations",
    tags=["Deployment Correlations"],
)


@router.get(
    "/incident/{incident_id}",
    response_model=DeploymentCorrelationResponse,
)
def get_incident_deployment_correlations(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    try:
        return correlate_incident_deployments(db, incident_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )
