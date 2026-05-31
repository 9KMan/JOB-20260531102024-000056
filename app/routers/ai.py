import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.api_key import APIKey
from app.models.job import Job
from app.schemas.ai import AICompletionRequest, AICompletionResponse, AIModelsResponse
import hashlib

router = APIRouter()


def get_api_key_from_header(request: Request) -> str:
    auth = request.headers.get("X-API-Key")
    if not auth:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing API key")
    return auth


async def validate_api_key(request: Request, db: AsyncSession):
    api_key = get_api_key_from_header(request)
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    result = await db.execute(
        select(APIKey).where(APIKey.key_hash == key_hash, APIKey.is_active == True)
    )
    db_key = result.scalar_one_or_none()
    if not db_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    # Update last_used_at
    from datetime import datetime
    db_key.last_used_at = datetime.utcnow()
    await db.commit()

    return db_key


@router.post("/ai/completions", response_model=AICompletionResponse)
async def create_completion(
    body: AICompletionRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    db_key = await validate_api_key(request, db)

    job = Job(
        id=uuid.uuid4(),
        user_id=db_key.user_id,
        type="ai_completion",
        status="pending",
        input_data=body.model_dump(),
    )
    db.add(job)
    await db.commit()

    # Process synchronously for MVP (in production would use BullMQ)
    from app.services.openai_service import OpenAIService
    job.status = "processing"
    await db.commit()

    try:
        openai_service = OpenAIService()
        result = await openai_service.create_completion(
            model=body.model,
            prompt=body.prompt,
            temperature=body.temperature,
            max_tokens=body.max_tokens,
        )
        job.status = "done"
        job.output_data = result
        from datetime import datetime
        job.completed_at = datetime.utcnow()
    except Exception as e:
        job.status = "failed"
        job.error_msg = str(e)

    await db.commit()

    return AICompletionResponse(
        job_id=str(job.id),
        status=job.status,
        result=job.output_data,
    )


@router.get("/ai/models", response_model=AIModelsResponse)
async def list_models(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    await validate_api_key(request, db)

    return AIModelsResponse(models=["gpt-4o-mini", "gpt-4o", "gpt-3.5-turbo"])