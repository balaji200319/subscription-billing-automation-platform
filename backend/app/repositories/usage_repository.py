from typing import List, Optional, Tuple
from sqlalchemy import select, desc, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import UsageRecord

class UsageRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, customer_id: str, subscription_id: str, metric: str, quantity: float, unit_price: float, amount: float, description: str = None, recorded_at=None):
        usage = UsageRecord(
            customer_id=customer_id,
            subscription_id=subscription_id,
            metric=metric,
            quantity=quantity,
            unit_price=unit_price,
            amount=amount,
            description=description,
            recorded_at=recorded_at,
        )
        self.session.add(usage)
        await self.session.commit()
        await self.session.refresh(usage)
        return usage

    async def get_by_id(self, usage_id: str) -> Optional[UsageRecord]:
        q = select(UsageRecord).where(UsageRecord.id == usage_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def list(self, page: int = 1, size: int = 20, customer_id: Optional[str] = None, subscription_id: Optional[str] = None, metric: Optional[str] = None, billed: Optional[bool] = None) -> Tuple[List[UsageRecord], int]:
        q = select(UsageRecord)
        conditions = []
        if customer_id:
            conditions.append(UsageRecord.customer_id == customer_id)
        if subscription_id:
            conditions.append(UsageRecord.subscription_id == subscription_id)
        if metric:
            conditions.append(UsageRecord.metric == metric)
        if billed is not None:
            conditions.append(UsageRecord.billed == billed)
        if conditions:
            q = q.where(*conditions)
        total_q = select(func.count()).select_from(q.subquery())
        q = q.order_by(desc(UsageRecord.recorded_at)).offset((page - 1) * size).limit(size)
        res = await self.session.execute(q)
        items = res.scalars().all()
        total_res = await self.session.execute(total_q)
        total = total_res.scalar_one()
        return items, int(total)

    async def list_unbilled_for_subscription(self, subscription_id: str, start_date, end_date):
        q = select(UsageRecord).where(
            UsageRecord.subscription_id == subscription_id,
            UsageRecord.billed == False,
            UsageRecord.recorded_at >= start_date,
            UsageRecord.recorded_at <= end_date,
        )
        res = await self.session.execute(q)
        return res.scalars().all()

    async def mark_as_billed(self, usage: UsageRecord, invoice_id: str):
        usage.billed = True
        usage.invoice_id = invoice_id
        self.session.add(usage)
        await self.session.commit()
        await self.session.refresh(usage)
        return usage
