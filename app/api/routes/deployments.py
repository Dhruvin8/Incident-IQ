
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.deployment import (
    DeploymentCreate,
    DeploymentResponse,
)
from app.services.deployment_service import (
    create_deployment,
    get_all_deployments,
    get_deployments_by_service,
)


router = APIRouter(
    prefix="/api/v1/deployments",
    tags=["Deployments"],
)


@router.post("/", response_model=DeploymentResponse, status_code=201)
def create_deployment_event(
    payload: DeploymentCreate,
    db: Session = Depends(get_db),
):
    return create_deployment(db, payload)


@router.get("/", response_model=list[DeploymentResponse])
def list_deployments(
    db: Session = Depends(get_db),
):
    return get_all_deployments(db)


@router.get("/service/{service_name}", response_model=list[DeploymentResponse])
def list_deployments_by_service(
    service_name: str,
    db: Session = Depends(get_db),
):
    return get_deployments_by_service(db, service_name)
