from typing import List, Optional
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Notification

class NotificationRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, notification: Notification) -> Notification:
        self.session.add(notification)
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def get_by_id(self, notification_id: str) -> Optional[Notification]:
        q = select(Notification).where(Notification.id == notification_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def list_for_user(self, user_id: Optional[str]=None, customer_id: Optional[str]=None, unread_only: bool=False, limit: int=50, offset: int=0) -> List[Notification]:
        q = select(Notification)
        if user_id:
            q = q.where(Notification.user_id == user_id)
        if customer_id:
            q = q.where(Notification.customer_id == customer_id)
        if unread_only:
            q = q.where(Notification.read == False)
        q = q.order_by(desc(Notification.created_at)).limit(limit).offset(offset)
        res = await self.session.execute(q)
        return res.scalars().all()

    async def mark_read(self, notification: Notification) -> Notification:
        notification.read = True
        self.session.add(notification)
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def mark_unread(self, notification: Notification) -> Notification:
        notification.read = False
        self.session.add(notification)
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def count_unread(self, user_id: Optional[str]=None, customer_id: Optional[str]=None) -> int:
        q = select(Notification)
        if user_id:
            q = q.where(Notification.user_id == user_id)
        if customer_id:
            q = q.where(Notification.customer_id == customer_id)
        q = q.where(Notification.read == False)
        res = await self.session.execute(q)
        return len(res.scalars().all())
