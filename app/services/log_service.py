
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.log import Log
from app.schemas.log import LogCreate, LogLevel


def create_log(
    db: Session,
    data: LogCreate,
) -> Log:
    log = Log(
        service_name=data.service_name,
        level=data.level,
        message=data.message,
        incident_id=data.incident_id,
    )

    db.add(log)

    try:
        db.commit()
        db.refresh(log)
        return log

    except Exception:
        db.rollback()
        raise


def get_all_logs(db: Session) -> list[Log]:
    return db.query(Log).order_by(
        Log.timestamp.desc()
    ).all()


def get_logs_by_service(
    db: Session,
    service_name: str,
) -> list[Log]:
    return db.query(Log).filter(
        Log.service_name == service_name
    ).order_by(
        Log.timestamp.desc()
    ).all()


def get_logs_by_level(
    db: Session,
    level: LogLevel,
) -> list[Log]:
    return db.query(Log).filter(
        Log.level == level
    ).order_by(
        Log.timestamp.desc()
    ).all()


def get_logs_by_incident(
    db: Session,
    incident_id: UUID,
) -> list[Log]:
    return db.query(Log).filter(
        Log.incident_id == incident_id
    ).order_by(
        Log.timestamp.desc()
    ).all()
