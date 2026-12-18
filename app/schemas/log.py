from datetime import datetime
from enum import Enum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class LogLevel(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


class LogCreate(BaseModel):
    service_name: str = Field(min_length=2, max_length=100)
    level: LogLevel
    message: str = Field(min_length=1)
    incident_id: UUID | None = None


class LogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    timestamp: datetime
    service_name: str
    level: LogLevel
    message: str
    incident_id: UUID | None