
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.investigation import (
    InvestigationCreate,
    InvestigationResponse,
    InvestigationUpdate,
    IncidentLogAnalysisResponse,
    UnifiedIncidentAnalysisResponse,
    IncidentTimelineResponse,
    MultiAgentInvestigationResponse,
)
from app.services import investigation_service, incident_service
from app.services.incident_timeline_service import (
    analyze_incident_timeline,
)
from app.schemas.log import LogResponse
from app.services.unified_investigation_service import (
    analyze_incident as analyze_unified_incident,
)

from app.schemas.investigation import RootCauseAnalysisResponse
from app.services.root_cause_analysis_service import (
    analyze_root_cause,
)

from app.services.investigation_graph_service import (
    run_multi_agent_investigation,
)

from app.schemas.investigation import (
    RemediationAnalysisResponse,
)

from app.services.remediation_service import (
    generate_remediation_recommendations,
)
from app.schemas.evaluation import (
    InvestigationEvaluationResponse,
    IncidentAnalysisReportResponse,
)
from app.services.investigation_evaluation_service import evaluate_investigation
router = APIRouter()


@router.post(
    "/",
    response_model=InvestigationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_investigation(
    data: InvestigationCreate,
    db: Session = Depends(get_db),
):
    investigation = investigation_service.create_investigation(
        db,
        data,
    )

    if investigation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return investigation

@router.get(
    "/incident/{incident_id}",
    response_model=list[InvestigationResponse],
)
def get_investigations_by_incident(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    return investigation_service.get_investigations_by_incident(
        db,
        incident_id,
    )
    
@router.get(
    "/{investigation_id}",
    response_model=InvestigationResponse,
)
def get_investigation(
    investigation_id: UUID,
    db: Session = Depends(get_db),
):
    investigation = investigation_service.get_investigation_by_id(
        db,
        investigation_id,
    )

    if investigation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found",
        )

    return investigation

@router.patch(
    "/{investigation_id}",
    response_model=InvestigationResponse,
)
def update_investigation(
    investigation_id: UUID,
    data: InvestigationUpdate,
    db: Session = Depends(get_db),
):
    investigation = investigation_service.update_investigation(
        db,
        investigation_id,
        data,
    )

    if investigation is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Investigation not found",
        )

    return investigation

@router.get(
    "/incident/{incident_id}/logs",
    response_model=list[LogResponse],
)
def get_incident_logs(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    return investigation_service.get_incident_logs(
        db,
        incident_id,
    )

@router.get(
    "/incident/{incident_id}/analysis",
    response_model=IncidentLogAnalysisResponse,
)
def analyze_incident(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    incident = incident_service.get_incident_by_id(
        db,
        incident_id,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    result = investigation_service.analyze_incident_logs(
        db,
        incident_id,
    )

    return result


@router.get(
    "/incident/{incident_id}/unified-analysis",
    response_model=UnifiedIncidentAnalysisResponse,
)
def get_unified_incident_analysis(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    incident = incident_service.get_incident_by_id(
        db,
        incident_id,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return analyze_unified_incident(
        db,
        incident_id,
    )

@router.get(
    "/incident/{incident_id}/timeline",
    response_model=IncidentTimelineResponse,
)
def get_incident_timeline(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    incident = incident_service.get_incident_by_id(
        db,
        incident_id,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return analyze_incident_timeline(
        db,
        incident_id,
    )
    
@router.get(
    "/incident/{incident_id}/root-cause",
    response_model=RootCauseAnalysisResponse,
)
def get_incident_root_cause(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    incident = incident_service.get_incident_by_id(
        db,
        incident_id,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return analyze_root_cause(
        db,
        incident_id,
    )
    
@router.get(
    "/incident/{incident_id}/multi-agent-analysis",
    response_model=MultiAgentInvestigationResponse,
)
def get_multi_agent_investigation(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    incident = incident_service.get_incident_by_id(
        db,
        incident_id,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    return run_multi_agent_investigation(
        db,
        incident_id,
    )
    
@router.get(
    "/incident/{incident_id}/remediation",
    response_model=RemediationAnalysisResponse,
)
def get_incident_remediation(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    incident = incident_service.get_incident_by_id(
        db,
        incident_id,
    )

    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )

    investigation = run_multi_agent_investigation(
        db,
        incident_id,
    )

    return generate_remediation_recommendations(
        investigation,
    )

@router.get(
    "/incident/{incident_id}/evaluation",
    response_model=InvestigationEvaluationResponse,
)
def get_incident_investigation_evaluation(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    incident = incident_service.get_incident_by_id(db, incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )
    investigation = run_multi_agent_investigation(db, incident_id)
    return evaluate_investigation(investigation)


@router.get(
    "/incident/{incident_id}/complete-analysis",
    response_model=IncidentAnalysisReportResponse,
)
def get_complete_incident_analysis(
    incident_id: UUID,
    db: Session = Depends(get_db),
):
    incident = incident_service.get_incident_by_id(db, incident_id)
    if incident is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Incident not found",
        )
    investigation = run_multi_agent_investigation(db, incident_id)
    remediation = generate_remediation_recommendations(investigation)
    evaluation = evaluate_investigation(investigation)
    return {
        "incident_id": incident_id,
        "investigation": investigation,
        "remediation": remediation.model_dump(mode="json"),
        "evaluation": evaluation,
    }
