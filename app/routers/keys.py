import secrets
import hashlib
import uuid
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.api_key import APIKey
from app.models.user import User
from app.services.encryption_service import EncryptionService
from app.core.security import hash_api_key

router = APIRouter()


def get_api_key_from_header(request: Request) -> str:
    auth = request.headers.get("X-API-Key")
    if not auth:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing API key")
    return auth


@router.get("/keys")
async def list_keys(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    api_key = get_api_key_from_header(request)
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    result = await db.execute(
        select(APIKey).where(APIKey.key_hash == key_hash, APIKey.is_active == True)
    )
    db_key = result.scalar_one_or_none()
    if not db_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    result = await db.execute(select(APIKey).where(APIKey.user_id == db_key.user_id))
    keys = result.scalars().all()

    return {"keys": [{"id": str(k.id), "key_prefix": k.key_prefix, "label": k.label, "is_active": k.is_active, "rate_limit": k.rate_limit, "created_at": k.created_at.isoformat(), "last_used_at": k.last_used_at.isoformat() if k.last_used_at else None} for k in keys]}


@router.post("/keys")
async def create_key(
    request: Request,
    label: str = None,
    rate_limit: int = 60,
    db: AsyncSession = Depends(get_db),
):
    api_key = get_api_key_from_header(request)
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    result = await db.execute(
        select(APIKey).where(APIKey.key_hash == key_hash, APIKey.is_active == True)
    )
    db_key = result.scalar_one_or_none()
    if not db_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    # Generate new API key
    new_key = secrets.token_urlsafe(32)
    new_key_hash = hashlib.sha256(new_key.encode()).hexdigest()
    new_key_prefix = new_key[:8]

    enc_service = EncryptionService()
    encrypted_value = enc_service.encrypt(new_key)

    new_api_key = APIKey(
        id=uuid.uuid4(),
        user_id=db_key.user_id,
        key_hash=new_key_hash,
        key_prefix=new_key_prefix,
        encrypted_value=encrypted_value,
        label=label,
        rate_limit=rate_limit,
    )
    db.add(new_api_key)
    await db.commit()

    return {"api_key": new_key, "key_prefix": new_key_prefix, "id": str(new_api_key.id)}


@router.delete("/keys/{key_id}")
async def revoke_key(
    key_id: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    api_key = get_api_key_from_header(request)
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    result = await db.execute(
        select(APIKey).where(APIKey.key_hash == key_hash, APIKey.is_active == True)
    )
    db_key = result.scalar_one_or_none()
    if not db_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid API key")

    result = await db.execute(select(APIKey).where(APIKey.id == uuid.UUID(key_id)))
    key_to_revoke = result.scalar_one_or_none()
    if not key_to_revoke or key_to_revoke.user_id != db_key.user_id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Key not found")

    key_to_revoke.is_active = False
    await db.commit()

    return {"status": "revoked"}