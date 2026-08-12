from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from app.models_extras import APIKey
from typing import List, Optional
from datetime import datetime

class APIKeyRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, key: str, description: str = None, owner_id: Optional[str] = None) -> APIKey:
        api = APIKey(key=key, description=description, owner_id=owner_id)
        self.session.add(api)
        await self.session.commit()
        await self.session.refresh(api)
        return api

    async def get_by_key(self, key: str) -> Optional[APIKey]:
        q = select(APIKey).where(APIKey.key == key, APIKey.active == True, APIKey.revoked == False)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def list(self) -> List[APIKey]:
        q = select(APIKey).order_by(APIKey.created_at.desc())
        res = await self.session.execute(q)
        return res.scalars().all()

    async def revoke(self, api_key_id: str):
        q = update(APIKey).where(APIKey.id == api_key_id).values(revoked=True, active=False)
        await self.session.execute(q)
        await self.session.commit()

    async def delete(self, api_key_id: str):
        q = delete(APIKey).where(APIKey.id == api_key_id)
        await self.session.execute(q)
        await self.session.commit()

    async def touch_last_used(self, api_key: APIKey):
        api_key.last_used_at = datetime.utcnow()
        self.session.add(api_key)
        await self.session.commit()
        await self.session.refresh(api_key)
        return api_key
