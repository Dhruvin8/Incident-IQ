from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.scenario import ScenarioCreate, ScenarioResponse
from app.services.scenario_service import generate_scenario


router = APIRouter(
    prefix="/api/v1/scenarios",
    tags=["Scenarios"],
)


@router.post("/", response_model=ScenarioResponse)
def create_scenario(
    payload: ScenarioCreate,
    db: Session = Depends(get_db),
):
    try:
        return generate_scenario(db, payload.scenario)
    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )