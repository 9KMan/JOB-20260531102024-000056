import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import Response
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.api_key import APIKey
from app.models.job import Job
from app.config import settings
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


@router.post("/generate/pdf")
async def generate_pdf(
    html: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    if not settings.FEATURE_PDF_ENABLED:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="PDF generation disabled")

    db_key = await validate_api_key(request, db)

    from app.services.pdf_service import PDFService
    pdf_service = PDFService()
    pdf_bytes = await pdf_service.generate_pdf(html)

    return Response(content=pdf_bytes, media_type="application/pdf", headers={"Content-Disposition": "attachment; filename=generated.pdf"})