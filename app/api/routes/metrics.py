
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.services.metric_analysis_service import analyze_incident_metrics
from app.core.database import get_db
from app.schemas.metric import MetricCreate, MetricResponse, MetricHealthResponse, IncidentMetricAnalysisResponse
from app.services.metric_service import (
    create_metric,
    get_all_metrics,
    get_metrics_by_service,
    get_metrics_by_incident,
)


router = APIRouter(
    prefix="/api/v1/metrics",
    tags=["Metrics"],
)


@router.post("/", response_model=MetricResponse, status_code=201)
def ingest_metric(
    metric_data: MetricCreate,
    db: Session = Depends(get_db),
):
    try:
        return create_metric(db, metric_data)
    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )

@router.get("/", response_model=list[MetricResponse])
def list_metrics(
    db: Session = Depends(get_db),
):
    return get_all_metrics(db)


@router.get("/service/{service_name}", response_model=list[MetricResponse])
def list_metrics_by_service(
    service_name: str,
    db: Session = Depends(get_db),
):
    return get_metrics_by_service(db, service_name)


@router.get("/incident/{incident_id}", response_model=list[MetricResponse])
def list_metrics_by_incident(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    return get_metrics_by_incident(db, incident_id)

@router.get(
    "/incident/{incident_id}/analysis",
    response_model=IncidentMetricAnalysisResponse,
)
def get_incident_metric_analysis(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    try:
        return analyze_incident_metrics(db, incident_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=404,
            detail=str(exc),
        )