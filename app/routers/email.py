import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.api_key import APIKey
from app.models.job import Job
from app.schemas.email import EmailRequest, EmailResponse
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

    from datetime import datetime
    db_key.last_used_at = datetime.utcnow()
    await db.commit()

    return db_key


@router.post("/notify/email", response_model=EmailResponse)
async def send_email(
    body: EmailRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    db_key = await validate_api_key(request, db)

    job = Job(
        id=uuid.uuid4(),
        user_id=db_key.user_id,
        type="email",
        status="pending",
        input_data=body.model_dump(),
    )
    db.add(job)
    await db.commit()

    from app.services.sendgrid_service import SendGridService
    job.status = "processing"
    await db.commit()

    try:
        sg_service = SendGridService()
        message_id = await sg_service.send_email(
            to=body.to,
            subject=body.subject,
            template_id=body.template_id,
            dynamic_data=body.dynamic_data,
        )
        job.status = "done"
        job.output_data = {"message_id": message_id}
        from datetime import datetime
        job.completed_at = datetime.utcnow()
    except Exception as e:
        job.status = "failed"
        job.error_msg = str(e)

    await db.commit()

    return EmailResponse(
        job_id=str(job.id),
        status=job.status,
        message_id=job.output_data.get("message_id") if job.output_data else None,
    )