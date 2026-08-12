from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.coupon_repository import CouponRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.customer_repository import CustomerRepository
from app.models import Coupon
from typing import Optional, List, Dict, Any

class CouponService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = CouponRepository(session)
        self.subscription_repo = SubscriptionRepository(session)
        self.plan_repo = PlanRepository(session)
        self.customer_repo = CustomerRepository(session)

    async def create_coupon(self, payload):
        coupon = await self.repo.create(**payload.dict())
        await self.repo.add_audit_log(None, 'create_coupon', str(coupon.id), f'created coupon {coupon.code}')
        return coupon

    async def get_coupon(self, coupon_id: str):
        return await self.repo.get_by_id(coupon_id)

    async def get_by_code(self, code: str):
        return await self.repo.get_by_code(code)

    async def update_coupon(self, coupon_id: str, payload):
        coupon = await self.repo.get_by_id(coupon_id)
        if not coupon:
            return None
        data = payload.dict(exclude_unset=True)
        if 'code' in data and data['code']:
            data['code'] = data['code'].strip().upper()
        updated = await self.repo.update(coupon, **data)
        await self.repo.add_audit_log(None, 'update_coupon', str(coupon.id), f'updated coupon {coupon.code}')
        return updated

    async def delete_coupon(self, coupon_id: str):
        coupon = await self.repo.get_by_id(coupon_id)
        if not coupon:
            return False
        await self.repo.delete(coupon)
        await self.repo.add_audit_log(None, 'delete_coupon', str(coupon.id), f'deleted coupon {coupon.code}')
        return True

    async def list_coupons(
        self,
        page: int = 1,
        size: int = 10,
        search: Optional[str] = None,
        active: Optional[bool] = None,
        customer_id: Optional[str] = None,
        plan_id: Optional[str] = None,
        sort_by: str = 'created_at',
        sort_order: str = 'desc',
    ):
        return await self.repo.list(page=page, size=size, search=search, active=active, customer_id=customer_id, plan_id=plan_id, sort_by=sort_by, sort_order=sort_order)

    async def validate_coupon(self, coupon: Coupon, customer_id: Optional[str] = None, plan_id: Optional[str] = None):
        if coupon is None:
            raise ValueError('Coupon not found')
        if not coupon.active:
            raise ValueError('Coupon is not active')
        if coupon.expires_at and coupon.expires_at < datetime.utcnow():
            raise ValueError('Coupon has expired')
        if coupon.customer_id and str(coupon.customer_id) != str(customer_id):
            raise ValueError('Coupon is restricted to another customer')
        if coupon.plan_id and str(coupon.plan_id) != str(plan_id):
            raise ValueError('Coupon is restricted to another plan')
        total_redemptions = await self.repo.count_redemptions(coupon.id)
        if coupon.max_redemptions is not None and total_redemptions >= coupon.max_redemptions:
            raise ValueError('Coupon has reached maximum usage')
        if coupon.max_redemptions_per_customer is not None and customer_id:
            customer_redemptions = await self.repo.count_redemptions(coupon.id, customer_id)
            if customer_redemptions >= coupon.max_redemptions_per_customer:
                raise ValueError('Customer has reached coupon usage limit')
        return True

    async def apply_coupon_to_subscription(self, subscription_id: str, coupon_code: str, actor_id: Optional[str] = None):
        subscription = await self.subscription_repo.get_by_id(subscription_id)
        if not subscription:
            raise ValueError('Subscription not found')
        coupon = await self.repo.get_by_code(coupon_code)
        if not coupon:
            raise ValueError('Coupon not found')
        await self.validate_coupon(coupon, customer_id=subscription.customer_id, plan_id=subscription.plan_id)
        subscription.coupon_id = coupon.id
        await self.subscription_repo.update(subscription)
        await self.repo.add_audit_log(actor_id, 'apply_coupon', f'subscription:{subscription.id}', f'coupon={coupon.code}')
        return coupon

    async def get_redemptions(self, coupon_id: str):
        return await self.repo.get_redemptions(coupon_id)

    async def add_redemption(self, coupon_id: str, customer_id: Optional[str], plan_id: Optional[str], subscription_id: Optional[str], invoice_id: Optional[str], discount_amount: float):
        return await self.repo.add_redemption(coupon_id, customer_id, plan_id, subscription_id, invoice_id, discount_amount)
