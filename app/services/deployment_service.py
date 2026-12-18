
from sqlalchemy.orm import Session

from app.models.deployment import Deployment
from app.schemas.deployment import DeploymentCreate


def create_deployment(
    db: Session,
    deployment_data: DeploymentCreate,
) -> Deployment:

    deployment = Deployment(
        service_name=deployment_data.service_name,
        version=deployment_data.version,
        environment=deployment_data.environment,
        status=deployment_data.status.value,
    )

    try:
        db.add(deployment)
        db.commit()
        db.refresh(deployment)
        return deployment

    except Exception:
        db.rollback()
        raise


def get_all_deployments(db: Session) -> list[Deployment]:
    return (
        db.query(Deployment)
        .order_by(Deployment.deployed_at.desc())
        .all()
    )


def get_deployments_by_service(
    db: Session,
    service_name: str,
) -> list[Deployment]:

    return (
        db.query(Deployment)
        .filter(Deployment.service_name == service_name)
        .order_by(Deployment.deployed_at.desc())
        .all()
    )
