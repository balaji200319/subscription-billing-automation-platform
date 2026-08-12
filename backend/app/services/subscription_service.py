import random
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.customer_repository import CustomerRepository
from app.repositories.coupon_repository import CouponRepository
from app.repositories.invoice_repository import InvoiceRepository
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Tuple, List, Optional, Dict, Any
from datetime import datetime, timedelta
from app.models import Subscription, AuditLog, Invoice, InvoiceItem, BillingCycle
from app.core.config import settings

class SubscriptionService:
    def __init__(self, session: AsyncSession):
        self.repo = SubscriptionRepository(session)
        self.plan_repo = PlanRepository(session)
        self.customer_repo = CustomerRepository(session)
        self.coupon_repo = CouponRepository(session)
        self.session = session

    async def _write_audit(self, actor_id: Optional[str], action: str, resource: str, detail: str = ''):
        al = AuditLog(actor_id=actor_id, action=action, resource=resource, detail=detail)
        self.session.add(al)
        await self.session.commit()

    async def _next_period(self, period_start: datetime, billing_cycle: str) -> datetime:
        if billing_cycle == 'daily':
            return period_start + timedelta(days=1)
        if billing_cycle == 'weekly':
            return period_start + timedelta(weeks=1)
        if billing_cycle == 'monthly':
            return period_start + timedelta(days=30)
        if billing_cycle == 'quarterly':
            return period_start + timedelta(days=90)
        if billing_cycle in ('half-yearly', 'half_yearly', 'halfyear'):
            return period_start + timedelta(days=182)
        if billing_cycle in ('yearly', 'annual'):
            return period_start + timedelta(days=365)
        return period_start + timedelta(days=30)

    async def _resolve_plan(self, plan_identifier: str):
        if not plan_identifier:
            return None
        plan = await self.plan_repo.get_by_id(plan_identifier)
        if plan:
            return plan
        return await self.plan_repo.get_by_slug(plan_identifier)

    async def _get_current_billing_period(self, subscription: Subscription):
        plan = await self.plan_repo.get_by_id(subscription.plan_id) if subscription.plan_id else None
        now = datetime.utcnow()
        # If trialing, use the trial window
        if subscription.status == 'trialing' and subscription.trial_end:
            return subscription.start_date or now, subscription.trial_end

        result = await self.session.execute(
            select(BillingCycle)
            .where(BillingCycle.subscription_id == subscription.id)
            .order_by(BillingCycle.period_end.desc())
        )
        cycles = [c for c in result.scalars().all() if c.period_end]
        if cycles:
            current = next((c for c in cycles if c.period_end and c.period_end >= now), None)
            if current:
                return current.period_start or subscription.start_date or now, current.period_end
            last = cycles[0]
            period_start = last.period_end or last.period_start or subscription.start_date or now
            period_end = await self._next_period(period_start, plan.billing_cycle if plan else 'monthly')
            return period_start, period_end

        period_start = subscription.start_date or now
        period_end = await self._next_period(period_start, plan.billing_cycle if plan else 'monthly')
        return period_start, period_end

    async def _create_adjustment_invoice(self, subscription: Subscription, amount: float, description: str, tax_amount: float = 0.0):
        invoice_repo = InvoiceRepository(self.session)
        invoice_number = f"INV-{int(datetime.utcnow().timestamp())}-{random.randint(1000,9999)}"
        invoice = Invoice(
            invoice_number=invoice_number,
            customer_id=subscription.customer_id,
            subscription_id=subscription.id,
            issued_at=datetime.utcnow(),
            due_date=datetime.utcnow(),
            subtotal=float(amount),
            tax=float(tax_amount),
            discount=0.0,
            total=float(amount + tax_amount),
            status='pending',
        )
        self.session.add(invoice)
        await self.session.commit()
        await self.session.refresh(invoice)
        item = InvoiceItem(description=description, quantity=1, unit_price=float(amount), total=float(amount))
        await invoice_repo.add_items(invoice, [item])
        return invoice

    async def preview_proration(self, subscription_id: str, new_plan_id: str) -> Dict[str, Any]:
        sub = await self.repo.get_by_id(subscription_id)
        if not sub:
            raise ValueError('Subscription not found')
        current_plan = await self.plan_repo.get_by_id(sub.plan_id) if sub.plan_id else None
        new_plan = await self._resolve_plan(new_plan_id)
        if not new_plan:
            raise ValueError('Target plan not found')
        period_start, period_end = await self._get_current_billing_period(sub)
        now = datetime.utcnow()
        total_seconds = max((period_end - period_start).total_seconds(), 1)
        remaining_seconds = max((period_end - now).total_seconds(), 0)
        remaining_days = remaining_seconds / 86400.0
        total_days = total_seconds / 86400.0
        remaining_fraction = remaining_seconds / total_seconds
        old_price = float(current_plan.price) if current_plan else 0.0
        new_price = float(new_plan.price)
        remaining_old_amount = round(old_price * remaining_fraction, 2)
        remaining_new_amount = round(new_price * remaining_fraction, 2)
        credit = round(max(0.0, remaining_old_amount - remaining_new_amount), 2)
        debit = round(max(0.0, remaining_new_amount - remaining_old_amount), 2)
        tax_rate = float(settings.TAX_RATE)
        tax = round(debit * tax_rate, 2) if debit > 0 else 0.0
        total_adjustment = round(debit + tax - credit, 2)
        change_type = 'upgrade' if new_price > old_price else 'downgrade' if new_price < old_price else 'same'
        return {
            'subscription_id': str(sub.id),
            'current_plan_id': str(current_plan.id) if current_plan else None,
            'current_plan_name': current_plan.name if current_plan else None,
            'new_plan_id': str(new_plan.id),
            'new_plan_name': new_plan.name,
            'billing_cycle': current_plan.billing_cycle if current_plan else new_plan.billing_cycle,
            'period_start': period_start.isoformat() if period_start else None,
            'period_end': period_end.isoformat() if period_end else None,
            'now': now.isoformat(),
            'total_days': round(total_days, 2),
            'remaining_days': round(remaining_days, 2),
            'remaining_old_amount': remaining_old_amount,
            'remaining_new_amount': remaining_new_amount,
            'credit': credit,
            'debit': debit,
            'tax': tax,
            'total_adjustment': total_adjustment,
            'change_type': change_type,
        }

    async def create_subscription(self, customer_id: str, plan_id: str, trial_days: Optional[int]=0, coupon_code: Optional[str]=None) -> Subscription:
        # validate
        customer = await self.customer_repo.get_by_id(customer_id)
        if not customer:
            raise ValueError('Customer not found')
        plan = await self.plan_repo.get_by_id(plan_id)
        if not plan:
            raise ValueError('Plan not found')

        coupon_id = None
        if coupon_code:
            coupon = await self.coupon_repo.get_by_code(coupon_code)
            if not coupon:
                raise ValueError('Coupon not found')
            # coupon validation
            if not coupon.active:
                raise ValueError('Coupon is not active')
            if coupon.expires_at and coupon.expires_at < datetime.utcnow():
                raise ValueError('Coupon has expired')
            if coupon.customer_id and str(coupon.customer_id) != str(customer.id):
                raise ValueError('Coupon is restricted to another customer')
            if coupon.plan_id and str(coupon.plan_id) != str(plan.id):
                raise ValueError('Coupon is restricted to another plan')
            total_redemptions = await self.coupon_repo.count_redemptions(coupon.id)
            if coupon.max_redemptions is not None and total_redemptions >= coupon.max_redemptions:
                raise ValueError('Coupon has reached maximum usage')
            if coupon.max_redemptions_per_customer is not None:
                customer_redemptions = await self.coupon_repo.count_redemptions(coupon.id, customer.id)
                if customer_redemptions >= coupon.max_redemptions_per_customer:
                    raise ValueError('Customer has reached coupon usage limit')
            coupon_id = coupon.id

        sub = await self.repo.create(
            customer_id=customer.id,
            plan_id=plan.id,
            coupon_id=coupon_id,
            status='active' if (not trial_days) else 'trialing',
            trial_end=(datetime.utcnow()+timedelta(days=trial_days) if trial_days else None),
            start_date=datetime.utcnow(),
            auto_renew=True,
        )
        await self._write_audit(None, 'create_subscription', f'subscription:{sub.id}', f'plan={plan.slug} customer={customer.email} coupon={coupon_code or "none"}')
        return sub

    async def get_subscription(self, subscription_id: str):
        return await self.repo.get_by_id(subscription_id)

    async def list_subscriptions(self, page:int=1, size:int=10, customer_id:Optional[str]=None, status:Optional[str]=None) -> Tuple[List, int]:
        return await self.repo.list(page=page, size=size, customer_id=customer_id, status=status)

    async def cancel_subscription(self, subscription_id: str, at_period_end: bool=False, actor_id: Optional[str]=None) -> bool:
        sub = await self.repo.get_by_id(subscription_id)
        if not sub:
            return False
        if at_period_end:
            sub.cancel_at_period_end = True
            await self.repo.update(sub)
            await self._write_audit(actor_id, 'cancel_subscription_scheduled', f'subscription:{sub.id}', 'cancel at period end')
            return True
        sub.status = 'cancelled'
        sub.end_date = datetime.utcnow()
        await self.repo.update(sub)
        await self._write_audit(actor_id, 'cancel_subscription', f'subscription:{sub.id}', 'cancelled immediately')
        return True

    async def resume_subscription(self, subscription_id: str, actor_id: Optional[str]=None) -> bool:
        sub = await self.repo.get_by_id(subscription_id)
        if not sub:
            return False
        if sub.status in ('paused', 'past_due'):
            sub.status = 'active'
            await self.repo.update(sub)
            await self._write_audit(actor_id, 'resume_subscription', f'subscription:{sub.id}')
            return True
        return False

    async def pause_subscription(self, subscription_id: str, actor_id: Optional[str]=None) -> bool:
        sub = await self.repo.get_by_id(subscription_id)
        if not sub:
            return False
        sub.status = 'paused'
        await self.repo.update(sub)
        await self._write_audit(actor_id, 'pause_subscription', f'subscription:{sub.id}')
        return True

    async def change_plan(self, subscription_id: str, new_plan_id: str, actor_id: Optional[str]=None, create_invoice: bool=True) -> bool:
        sub = await self.repo.get_by_id(subscription_id)
        if not sub:
            return False
        plan = await self._resolve_plan(new_plan_id)
        if not plan:
            return False
        old_plan = sub.plan_id
        preview = await self.preview_proration(subscription_id, new_plan_id)
        sub.plan_id = plan.id
        await self.repo.update(sub)
        await self._write_audit(actor_id, 'change_plan', f'subscription:{sub.id}', f'from={old_plan} to={plan.id}')
        if create_invoice and preview.get('total_adjustment') and abs(preview['total_adjustment']) > 0:
            amount = preview['debit'] if preview['debit'] > 0 else -preview['credit']
            description = f"Proration adjustment for plan change to {plan.name}"
            tax = preview['tax']
            await self._create_adjustment_invoice(sub, amount, description, tax_amount=tax)
        return True

    async def upgrade_plan(self, subscription_id: str, new_plan_id: str, actor_id: Optional[str]=None) -> bool:
        # alias to change_plan for now; business logic for proration goes here
        ok = await self.change_plan(subscription_id, new_plan_id, actor_id=actor_id)
        if ok:
            await self._write_audit(actor_id, 'upgrade_plan', f'subscription:{subscription_id}', f'new_plan={new_plan_id}')
        return ok

    async def downgrade_plan(self, subscription_id: str, new_plan_id: str, actor_id: Optional[str]=None) -> bool:
        ok = await self.change_plan(subscription_id, new_plan_id, actor_id=actor_id)
        if ok:
            await self._write_audit(actor_id, 'downgrade_plan', f'subscription:{subscription_id}', f'new_plan={new_plan_id}')
        return ok

    async def set_cancel_at_period_end(self, subscription_id: str, flag: bool, actor_id: Optional[str]=None) -> bool:
        sub = await self.repo.get_by_id(subscription_id)
        if not sub:
            return False
        sub.cancel_at_period_end = flag
        await self.repo.update(sub)
        await self._write_audit(actor_id, 'set_cancel_at_period_end', f'subscription:{sub.id}', str(flag))
        return True

    async def manual_renew(self, subscription_id: str, actor_id: Optional[str]=None) -> bool:
        sub = await self.repo.get_by_id(subscription_id)
        if not sub:
            return False
        # simplified: set status active and extend end_date by one billing period (basic monthly)
        sub.status = 'active'
        if sub.end_date:
            sub.end_date = sub.end_date + timedelta(days=30)
        else:
            sub.end_date = datetime.utcnow() + timedelta(days=30)
        await self.repo.update(sub)
        await self._write_audit(actor_id, 'manual_renew', f'subscription:{sub.id}')
        return True

    async def apply_coupon(self, subscription_id: str, coupon_code: str, actor_id: Optional[str] = None):
        sub = await self.repo.get_by_id(subscription_id)
        if not sub:
            raise ValueError('Subscription not found')
        coupon = await self.coupon_repo.get_by_code(coupon_code)
        if not coupon:
            raise ValueError('Coupon not found')
        if not coupon.active:
            raise ValueError('Coupon is not active')
        if coupon.expires_at and coupon.expires_at < datetime.utcnow():
            raise ValueError('Coupon has expired')
        if coupon.customer_id and str(coupon.customer_id) != str(sub.customer_id):
            raise ValueError('Coupon is restricted to another customer')
        if coupon.plan_id and str(coupon.plan_id) != str(sub.plan_id):
            raise ValueError('Coupon is restricted to another plan')
        total_redemptions = await self.coupon_repo.count_redemptions(coupon.id)
        if coupon.max_redemptions is not None and total_redemptions >= coupon.max_redemptions:
            raise ValueError('Coupon has reached maximum usage')
        if coupon.max_redemptions_per_customer is not None:
            customer_redemptions = await self.coupon_repo.count_redemptions(coupon.id, sub.customer_id)
            if customer_redemptions >= coupon.max_redemptions_per_customer:
                raise ValueError('Customer has reached coupon usage limit')
        sub.coupon_id = coupon.id
        await self.repo.update(sub)
        await self._write_audit(actor_id, 'apply_coupon', f'subscription:{sub.id}', f'coupon={coupon.code}')
        return coupon

    async def expire_trials(self):
        # check subscriptions in trialing state and set to active or cancelled if trial expired
        q = await self.session.execute("SELECT id, trial_end FROM subscriptions WHERE status = 'trialing' AND trial_end IS NOT NULL AND trial_end < now()")
        rows = q.fetchall()
        for r in rows:
            sid = r[0]
            sub = await self.repo.get_by_id(str(sid))
            if sub:
                # mark as active
                sub.status = 'active'
                await self.repo.update(sub)
                await self._write_audit(None, 'trial_expired', f'subscription:{sub.id}')
        return True
