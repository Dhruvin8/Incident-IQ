from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.schemas.runbook import (
    RunbookIngest,
    RunbookResponse,
    RunbookSearchRequest,
    RunbookSearchResponse,
)
from app.services.runbook_service import ingest_runbook, list_runbooks, search_runbooks

router = APIRouter(prefix="/api/v1/runbooks", tags=["Runbooks / RAG"])


@router.post("/ingest", response_model=RunbookResponse, status_code=201)
def ingest_runbook_document(payload: RunbookIngest, db: Session = Depends(get_db)):
    try:
        return ingest_runbook(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/", response_model=list[RunbookResponse])
def get_runbooks(db: Session = Depends(get_db)):
    return list_runbooks(db)


@router.post("/search", response_model=RunbookSearchResponse)
def search_runbook_documents(payload: RunbookSearchRequest, db: Session = Depends(get_db)):
    return search_runbooks(
        db,
        query=payload.query,
        service_name=payload.service_name,
        top_k=payload.top_k,
        generate_answer=payload.generate_answer,
    )
