from pydantic import BaseModel, Field
from typing import Optional


class AICompletionRequest(BaseModel):
    model: str = "gpt-4o-mini"
    prompt: str = Field(..., min_length=1)
    temperature: float = Field(default=0.7, ge=0, le=2)
    max_tokens: int = Field(default=500, ge=1, le=4096)


class AICompletionResponse(BaseModel):
    job_id: str
    status: str
    result: Optional[dict] = None


class AIModelsResponse(BaseModel):
    models: list[str]