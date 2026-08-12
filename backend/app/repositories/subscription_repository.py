from typing import List, Optional, Tuple
from sqlalchemy import select, desc, asc
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Subscription, Customer, Plan, BillingCycle
from sqlalchemy import func

class SubscriptionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **data) -> Subscription:
        s = Subscription(**data)
        self.session.add(s)
        await self.session.commit()
        await self.session.refresh(s)
        return s

    async def get_by_id(self, subscription_id: str) -> Optional[Subscription]:
        q = select(Subscription).where(Subscription.id == subscription_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def update(self, subscription: Subscription, **data) -> Subscription:
        for k, v in data.items():
            if v is not None:
                setattr(subscription, k, v)
        self.session.add(subscription)
        await self.session.commit()
        await self.session.refresh(subscription)
        return subscription

    async def delete(self, subscription: Subscription) -> None:
        await self.session.delete(subscription)
        await self.session.commit()

    async def list(self, page: int =1, size:int=10, customer_id: Optional[str]=None, status: Optional[str]=None) -> Tuple[List[Subscription], int]:
        q = select(Subscription)
        if customer_id:
            q = q.where(Subscription.customer_id == customer_id)
        if status:
            q = q.where(Subscription.status == status)
        total_q = select(func.count()).select_from(q.subquery())
        q = q.order_by(desc(Subscription.start_date))
        offset = (page-1)*size
        q = q.offset(offset).limit(size)
        res = await self.session.execute(q)
        items = res.scalars().all()
        total_res = await self.session.execute(total_q)
        total = total_res.scalar_one()
        return items, int(total)

    # billing cycles helper
    async def create_billing_cycle(self, subscription: Subscription, period_start, period_end, due_date) -> BillingCycle:
        bc = BillingCycle(subscription_id=subscription.id, period_start=period_start, period_end=period_end, due_date=due_date)
        self.session.add(bc)
        await self.session.commit()
        await self.session.refresh(bc)
        return bc

    async def list_due_billing_cycles(self, now) -> List[BillingCycle]:
        q = select(BillingCycle).where(BillingCycle.invoiced == False, BillingCycle.due_date <= now)
        res = await self.session.execute(q)
        return res.scalars().all()

    async def list_subscriptions_for_billing(self) -> List[Subscription]:
        # subscriptions that are active and auto_renew=True
        q = select(Subscription).where(Subscription.status == 'active', Subscription.auto_renew == True)
        res = await self.session.execute(q)
        return res.scalars().all()
