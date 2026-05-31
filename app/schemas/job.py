from pydantic import BaseModel
from uuid import UUID
from datetime import datetime
from typing import Optional, Any


class JobResponse(BaseModel):
    id: UUID
    type: str
    status: str
    input_data: dict
    output_data: Optional[dict] = None
    error_msg: Optional[str] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class JobListResponse(BaseModel):
    jobs: list[JobResponse]