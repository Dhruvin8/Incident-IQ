
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.incident import Incident
from app.schemas.incident import (
    IncidentCreate,
    IncidentSeverity,
    IncidentStatus,
)


def create_incident(
    db: Session,
    data: IncidentCreate,
) -> Incident:
    incident = Incident(
        title=data.title,
        description=data.description,
        service_name=data.service_name,
        severity=data.severity,
        status=IncidentStatus.OPEN,
        created_at=datetime.now(timezone.utc),
    )

    try:
        db.add(incident)
        db.commit()
        db.refresh(incident)
        return incident

    except Exception:
        db.rollback()
        raise


def get_all_incidents(db: Session) -> list[Incident]:
    return db.query(Incident).order_by(
        Incident.created_at.desc()
    ).all()


def get_incident_by_id(
    db: Session,
    incident_id: UUID,
) -> Incident | None:
    return db.get(Incident, incident_id)


def update_incident_status(
    db: Session,
    incident_id: UUID,
    new_status: IncidentStatus,
) -> Incident | None:
    incident = db.get(Incident, incident_id)

    if incident is None:
        return None

    try:
        incident.status = new_status

        db.commit()
        db.refresh(incident)

        return incident

    except Exception:
        db.rollback()
        raise
