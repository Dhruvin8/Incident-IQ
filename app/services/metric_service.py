
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.metric import Metric
from app.schemas.metric import MetricCreate
from app.models.incident import Incident

def create_metric(
    db: Session,
    metric_data: MetricCreate,
) -> Metric:
    if metric_data.incident_id is not None:
        incident = (
            db.query(Incident)
            .filter(Incident.id == metric_data.incident_id)
            .first()
        )

        if incident is None:
            raise ValueError("Incident not found")

    metric = Metric(
        service_name=metric_data.service_name,
        metric_name=metric_data.metric_name,
        metric_value=metric_data.metric_value,
        unit=metric_data.unit,
        incident_id=metric_data.incident_id,
    )

    try:
        db.add(metric)
        db.commit()
        db.refresh(metric)
        return metric
    except Exception:
        db.rollback()
        raise

def get_all_metrics(db: Session) -> list[Metric]:
    return (
        db.query(Metric)
        .order_by(Metric.timestamp.desc())
        .all()
    )


def get_metrics_by_service(
    db: Session,
    service_name: str,
) -> list[Metric]:
    return (
        db.query(Metric)
        .filter(Metric.service_name == service_name)
        .order_by(Metric.timestamp.desc())
        .all()
    )


def get_metrics_by_incident(
    db: Session,
    incident_id: UUID,
) -> list[Metric]:
    return (
        db.query(Metric)
        .filter(Metric.incident_id == incident_id)
        .order_by(Metric.timestamp.desc())
        .all()
    )
