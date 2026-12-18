from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.log import LogCreate, LogResponse, LogLevel
from app.services import log_service
from uuid import UUID


router = APIRouter()


@router.post(
    "/",
    response_model=LogResponse,
    status_code=status.HTTP_201_CREATED,
)
def ingest_log(
    data: LogCreate,
    db: Session = Depends(get_db),
):
    return log_service.create_log(db, data)

@router.get("/", response_model=list[LogResponse])
def get_all_logs(
    db: Session = Depends(get_db),
):
    return log_service.get_all_logs(db)

@router.get(
    "/service/{service_name}",
    response_model=list[LogResponse],
)
def get_logs_by_service(
    service_name: str,
    db: Session = Depends(get_db),
):
    return log_service.get_logs_by_service(
        db,
        service_name,
    )
    
@router.get(
    "/level/{level}",
    response_model=list[LogResponse],
)
def get_logs_by_level(
    level: LogLevel,
    db: Session = Depends(get_db),
):
    return log_service.get_logs_by_level(
        db,
        level,
    )
    
@router.get(
    "/incident/{incident_id}",
    response_model=list[LogResponse],
)
def get_logs_by_incident(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    return log_service.get_logs_by_incident(
        db,
        incident_id,
    )