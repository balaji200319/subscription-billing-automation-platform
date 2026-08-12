from fastapi import Header, Depends, HTTPException, status
from app.db.session import async_session
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.api_key_repository import APIKeyRepository
from typing import AsyncGenerator

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session

async def require_api_key(x_api_key: str = Header(None, alias='X-API-Key'), session: AsyncSession = Depends(get_db)):
    if not x_api_key:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='API key required')
    repo = APIKeyRepository(session)
    api = await repo.get_by_key(x_api_key)
    if not api:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid or inactive API key')
    # record last used
    try:
        await repo.touch_last_used(api)
    except Exception:
        pass
    return api
