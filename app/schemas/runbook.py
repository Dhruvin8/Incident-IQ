from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


class RunbookIngest(BaseModel):
    title: str = Field(min_length=3, max_length=200)
    content: str = Field(min_length=30, max_length=500_000)
    service_name: str | None = Field(default=None, max_length=100)
    source: str | None = Field(default=None, max_length=500)


class RunbookResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    service_name: str | None
    source: str | None
    created_at: datetime


class RunbookSearchRequest(BaseModel):
    query: str = Field(min_length=3, max_length=1000)
    service_name: str | None = None
    top_k: int = Field(default=5, ge=1, le=10)
    generate_answer: bool = True


class RunbookSearchHit(BaseModel):
    runbook_id: UUID
    title: str
    source: str | None
    chunk_index: int
    score: float
    content: str


class RunbookSearchResponse(BaseModel):
    query: str
    answer: str
    retrieval_method: str
    results: list[RunbookSearchHit]
