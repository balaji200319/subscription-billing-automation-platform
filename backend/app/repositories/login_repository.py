from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.models_extras import LoginHistory, Device
from datetime import datetime

class LoginRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def record_login(self, user_id: str, ip: Optional[str], user_agent: Optional[str], success: bool = True):
        lh = LoginHistory(user_id=user_id, ip_address=ip, user_agent=user_agent, success=success)
        self.session.add(lh)
        await self.session.commit()
        await self.session.refresh(lh)
        return lh

    async def register_device(self, user_id: str, device_name: str, device_info: str):
        d = Device(user_id=user_id, device_name=device_name, device_info=device_info, last_seen_at=datetime.utcnow())
        self.session.add(d)
        await self.session.commit()
        await self.session.refresh(d)
        return d

    async def list_devices(self, user_id: str):
        q = await self.session.execute("SELECT id FROM devices WHERE user_id = :uid ORDER BY last_seen_at DESC", {'uid': user_id})
        rows = q.fetchall()
        devices = []
        for r in rows:
            d = await self.session.get(Device, r[0])
            if d:
                devices.append(d)
        return devices
