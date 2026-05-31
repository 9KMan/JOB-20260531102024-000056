from pydantic import BaseModel, Field, EmailStr
from typing import Optional


class EmailRequest(BaseModel):
    to: EmailStr
    subject: str = Field(..., min_length=1)
    template_id: Optional[str] = None
    dynamic_data: dict = Field(default_factory=dict)


class EmailResponse(BaseModel):
    job_id: str
    status: str
    message_id: Optional[str] = None