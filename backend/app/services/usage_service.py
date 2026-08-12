from datetime import datetime
from typing import Optional, List, Dict, Any
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.usage_repository import UsageRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.customer_repository import CustomerRepository
from app.models import UsageRecord

class UsageService:
    METRIC_PRICES = {
        'api': 'api_usage_price',
        'api_usage': 'api_usage_price',
        'storage': 'storage_usage_price',
        'email': 'email_usage_price',
        'sms': 'sms_usage_price',
        'active_user': 'active_user_price',
        'active_users': 'active_user_price',
        'seat': 'seat_price',
        'seats': 'seat_price',
    }

    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = UsageRepository(session)
        self.sub_repo = SubscriptionRepository(session)
        self.plan_repo = PlanRepository(session)
        self.customer_repo = CustomerRepository(session)

    async def _resolve_unit_price(self, subscription_id: str, metric: str, explicit_price: Optional[float] = None) -> float:
        if explicit_price is not None and explicit_price >= 0:
            return explicit_price
        sub = await self.sub_repo.get_by_id(subscription_id)
        if not sub or not sub.plan_id:
            return 0.0
        plan = await self.plan_repo.get_by_id(sub.plan_id)
        if not plan:
            return 0.0
        field_name = self.METRIC_PRICES.get(metric.lower())
        if not field_name:
            return 0.0
        return float(getattr(plan, field_name, 0.0))

    async def record_usage(self, customer_id: str, subscription_id: str, metric: str, quantity: float, unit_price: Optional[float] = None, description: Optional[str] = None, recorded_at: Optional[datetime] = None) -> UsageRecord:
        if quantity < 0:
            raise ValueError('Quantity must be non-negative')
        customer = await self.customer_repo.get_by_id(customer_id)
        if not customer:
            raise ValueError('Customer not found')
        subscription = await self.sub_repo.get_by_id(subscription_id)
        if not subscription:
            raise ValueError('Subscription not found')
        if str(subscription.customer_id) != str(customer.id):
            raise ValueError('Subscription does not belong to customer')
        price = await self._resolve_unit_price(subscription_id, metric, unit_price)
        amount = round(quantity * float(price), 2)
        recorded_at = recorded_at or datetime.utcnow()
        usage = await self.repo.create(
            customer_id=str(customer.id),
            subscription_id=str(subscription.id),
            metric=metric,
            quantity=quantity,
            unit_price=price,
            amount=amount,
            description=description,
            recorded_at=recorded_at,
        )
        return usage

    async def list_usage(self, page: int = 1, size: int = 20, customer_id: Optional[str] = None, subscription_id: Optional[str] = None, metric: Optional[str] = None, billed: Optional[bool] = None) -> Dict[str, Any]:
        items, total = await self.repo.list(page=page, size=size, customer_id=customer_id, subscription_id=subscription_id, metric=metric, billed=billed)
        return {'items': items, 'total': total, 'page': page, 'size': size}

    async def usage_summary(self, start: Optional[str] = None, end: Optional[str] = None) -> List[Dict[str, Any]]:
        now = datetime.utcnow()
        try:
            end_dt = datetime.fromisoformat(end) if end else now
        except Exception:
            end_dt = now
        try:
            start_dt = datetime.fromisoformat(start) if start else (end_dt.replace(hour=0, minute=0, second=0, microsecond=0))
        except Exception:
            start_dt = end_dt

        q = select(
            UsageRecord.metric,
            func.count(UsageRecord.id).label('records'),
            func.coalesce(func.sum(UsageRecord.quantity), 0).label('total_quantity'),
            func.coalesce(func.sum(UsageRecord.amount), 0).label('total_amount'),
        ).where(
            UsageRecord.recorded_at >= start_dt,
            UsageRecord.recorded_at <= end_dt,
        ).group_by(UsageRecord.metric).order_by(func.sum(UsageRecord.amount).desc())

        res = await self.session.execute(q)
        rows = res.fetchall()
        return [
            {
                'metric': r.metric,
                'records': int(r.records or 0),
                'total_quantity': float(r.total_quantity or 0),
                'total_amount': float(r.total_amount or 0),
            }
            for r in rows
        ]

    async def get_unbilled_usage(self, subscription_id: str, start_date, end_date):
        return await self.repo.list_unbilled_for_subscription(subscription_id, start_date, end_date)

    async def mark_usage_billed(self, usage_record: UsageRecord, invoice_id: str):
        return await self.repo.mark_as_billed(usage_record, invoice_id)
