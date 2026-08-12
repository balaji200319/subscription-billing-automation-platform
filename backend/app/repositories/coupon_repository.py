from typing import Optional, List, Tuple, Dict, Any
from sqlalchemy import select, desc, asc, func, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Coupon, CouponRedemption

class CouponRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **data) -> Coupon:
        coupon = Coupon(**data)
        self.session.add(coupon)
        await self.session.commit()
        await self.session.refresh(coupon)
        return coupon

    async def get_by_id(self, coupon_id: str) -> Optional[Coupon]:
        q = select(Coupon).where(Coupon.id == coupon_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def get_by_code(self, code: str) -> Optional[Coupon]:
        q = select(Coupon).where(func.upper(Coupon.code) == code.upper())
        res = await self.session.execute(q)
        return res.scalars().first()

    async def update(self, coupon: Coupon, **data) -> Coupon:
        for k, v in data.items():
            if v is not None:
                setattr(coupon, k, v)
        self.session.add(coupon)
        await self.session.commit()
        await self.session.refresh(coupon)
        return coupon

    async def delete(self, coupon: Coupon) -> None:
        await self.session.delete(coupon)
        await self.session.commit()

    async def list(
        self,
        page: int = 1,
        size: int = 10,
        search: Optional[str] = None,
        active: Optional[bool] = None,
        customer_id: Optional[str] = None,
        plan_id: Optional[str] = None,
        sort_by: str = 'created_at',
        sort_order: str = 'desc',
    ) -> Tuple[List[Coupon], int]:
        q = select(Coupon)
        filters = []
        if search:
            like = f"%{search}%"
            filters.append(or_(Coupon.code.ilike(like), Coupon.description.ilike(like)))
        if active is not None:
            filters.append(Coupon.active == active)
        if customer_id:
            filters.append(Coupon.customer_id == customer_id)
        if plan_id:
            filters.append(Coupon.plan_id == plan_id)
        if filters:
            q = q.where(and_(*filters))
        total_q = select(func.count()).select_from(q.subquery())
        col = getattr(Coupon, sort_by, None) or Coupon.created_at
        q = q.order_by(desc(col) if sort_order != 'asc' else asc(col))
        offset = (page - 1) * size
        q = q.offset(offset).limit(size)
        res = await self.session.execute(q)
        items = res.scalars().all()
        total_res = await self.session.execute(total_q)
        total = total_res.scalar_one()
        return items, int(total)

    async def count_redemptions(self, coupon_id: str, customer_id: Optional[str] = None) -> int:
        q = select(func.count()).select_from(CouponRedemption).where(CouponRedemption.coupon_id == coupon_id)
        if customer_id:
            q = q.where(CouponRedemption.customer_id == customer_id)
        res = await self.session.execute(q)
        return int(res.scalar_one() or 0)

    async def get_redemptions(self, coupon_id: str) -> List[CouponRedemption]:
        q = select(CouponRedemption).where(CouponRedemption.coupon_id == coupon_id).order_by(desc(CouponRedemption.redeemed_at))
        res = await self.session.execute(q)
        return res.scalars().all()

    async def add_redemption(self, coupon_id: str, customer_id: Optional[str], plan_id: Optional[str], subscription_id: Optional[str], invoice_id: Optional[str], discount_amount: float) -> CouponRedemption:
        redemption = CouponRedemption(
            coupon_id=coupon_id,
            customer_id=customer_id,
            plan_id=plan_id,
            subscription_id=subscription_id,
            invoice_id=invoice_id,
            discount_amount=discount_amount,
        )
        self.session.add(redemption)
        await self.session.commit()
        await self.session.refresh(redemption)
        return redemption

    async def add_audit_log(self, actor_id: Optional[str], action: str, resource: str, detail: str = ''):
        from app.models import AuditLog
        log = AuditLog(actor_id=actor_id, action=action, resource=resource, detail=detail)
        self.session.add(log)
        await self.session.commit()
        await self.session.refresh(log)
        return log
