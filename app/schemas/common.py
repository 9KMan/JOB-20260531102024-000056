from pydantic import BaseModel
from uuid import UUID
from datetime import datetime


class BaseResponse(BaseModel):
    class Config:
        from_attributes = True