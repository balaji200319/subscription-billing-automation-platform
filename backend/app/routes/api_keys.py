from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.core.deps import require_admin
from app.repositories import api_key_repository as api_key_repository_module
from app.services.api_key_service import APIKeyService
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix='/api/v1/admin/api-keys', tags=['admin','api-keys'])

async def get_db():
    async with async_session() as session:
        yield session

class CreateKeyPayload(BaseModel):
    description: Optional[str] = None
    owner_id: Optional[str] = None

@router.post('/', dependencies=[Depends(require_admin)])
async def create_key(payload: CreateKeyPayload, session: AsyncSession = Depends(get_db)):
    repo = api_key_repository_module.APIKeyRepository(session)
    svc = APIKeyService(repo)
    api = await svc.create_key(description=payload.description, owner_id=payload.owner_id)
    # return only the key value once
    return { 'id': str(api.id), 'key': api.key, 'description': api.description, 'created_at': api.created_at }

@router.get('/', dependencies=[Depends(require_admin)])
async def list_keys(session: AsyncSession = Depends(get_db)):
    repo = api_key_repository_module.APIKeyRepository(session)
    keys = await repo.list()
    return [ { 'id': str(k.id), 'description': k.description, 'active': k.active, 'revoked': k.revoked, 'owner_id': str(k.owner_id) if k.owner_id else None, 'created_at': k.created_at } for k in keys ]

@router.post('/{key_id}/revoke', dependencies=[Depends(require_admin)])
async def revoke_key(key_id: str, session: AsyncSession = Depends(get_db)):
    repo = api_key_repository_module.APIKeyRepository(session)
    await repo.revoke(key_id)
    return {'revoked': True}

@router.delete('/{key_id}', dependencies=[Depends(require_admin)])
async def delete_key(key_id: str, session: AsyncSession = Depends(get_db)):
    repo = api_key_repository_module.APIKeyRepository(session)
    await repo.delete(key_id)
    return {'deleted': True}
