from datetime import datetime, timedelta
from typing import List
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.customer_repository import CustomerRepository
from app.repositories.usage_repository import UsageRepository
from app.db.session import async_session
from app.models import Subscription, BillingCycle, Invoice, InvoiceItem, Coupon, CouponRedemption
import uuid
import random


class BillingService:
    def __init__(self, session):
        self.session = session
        self.sub_repo = SubscriptionRepository(session)
        self.plan_repo = PlanRepository(session)
        self.customer_repo = CustomerRepository(session)

    async def _next_period(self, period_start: datetime, billing_cycle: str):
        # billing_cycle: daily, weekly, monthly, quarterly, half-yearly, yearly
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
        # default monthly
        return period_start + timedelta(days=30)

    async def generate_billing_cycles(self) -> int:
        """Generate next billing cycles for active subscriptions without a next cycle."""
        now = datetime.utcnow()
        subs = await self.sub_repo.list_subscriptions_for_billing()
        created = 0
        for s in subs:
            # find latest billing cycle
            last = None
            if s.billing_cycles:
                # SQLAlchemy relationship may not be loaded; query latest
                cycles = sorted(s.billing_cycles, key=lambda x: x.period_end or datetime.min)
                last = cycles[-1] if cycles else None
            if last and last.period_end and last.period_end > now:
                continue
            period_start = last.period_end if last and last.period_end else s.start_date or now
            period_end = await self._next_period(period_start, (await self.plan_repo.get_by_id(s.plan_id)).billing_cycle)
            due_date = period_end
            await self.sub_repo.create_billing_cycle(s, period_start, period_end, due_date)
            created += 1
        return created

    async def process_due_billing_cycles(self) -> int:
        """Process due billing cycles: create invoices and mark cycles invoiced."""
        now = datetime.utcnow()
        cycles = await self.sub_repo.list_due_billing_cycles(now)
        usage_repo = UsageRepository(self.session)
        processed = 0
        for c in cycles:
            # fetch subscription and plan
            sub = await self.sub_repo.get_by_id(str(c.subscription_id))
            if not sub:
                continue
            plan = await self.plan_repo.get_by_id(sub.plan_id)
            customer = await self.customer_repo.get_by_id(sub.customer_id)
            coupon = None
            discount_amount = 0.0
            coupon_id = None
            if sub.coupon_id:
                coupon = await self.session.get(Coupon, sub.coupon_id)
                if coupon and coupon.active:
                    if coupon.expires_at and coupon.expires_at < datetime.utcnow():
                        coupon = None
                    elif coupon.customer_id and customer and str(coupon.customer_id) != str(customer.id):
                        coupon = None
                    elif coupon.plan_id and plan and str(coupon.plan_id) != str(plan.id):
                        coupon = None
                    else:
                        total_redemptions = await self.session.execute(
                            "SELECT COUNT(*) FROM coupon_redemptions WHERE coupon_id = :coupon_id",
                            {'coupon_id': str(coupon.id)}
                        )
                        total_redemptions = int(total_redemptions.scalar_one() or 0)
                        if coupon.max_redemptions is not None and total_redemptions >= coupon.max_redemptions:
                            coupon = None
                        else:
                            if coupon.max_redemptions_per_customer is not None and customer:
                                cust_count = await self.session.execute(
                                    "SELECT COUNT(*) FROM coupon_redemptions WHERE coupon_id = :coupon_id AND customer_id = :customer_id",
                                    {'coupon_id': str(coupon.id), 'customer_id': str(customer.id)}
                                )
                                customer_redemptions = int(cust_count.scalar_one() or 0)
                                if customer_redemptions >= coupon.max_redemptions_per_customer:
                                    coupon = None
                            if coupon is not None and plan:
                                if coupon.discount_type == 'percentage':
                                    discount_amount = float(plan.price) * float(coupon.discount_value) / 100.0
                                else:
                                    discount_amount = float(min(plan.price if plan else 0, coupon.discount_value))
                                coupon_id = coupon.id
                                if not coupon.recurring:
                                    sub.coupon_id = None
                                    await self.repo.update(sub)
            invoice_items = []
            subtotal = 0.0
            if plan and float(plan.price) > 0:
                subscription_item = InvoiceItem(
                    description=f"{plan.name} subscription ({plan.billing_cycle})",
                    quantity=1,
                    unit_price=float(plan.price),
                    total=float(plan.price),
                )
                invoice_items.append(subscription_item)
                subtotal += float(plan.price)

            unbilled_usage = await usage_repo.list_unbilled_for_subscription(sub.id, c.period_start, c.period_end)
            usage_total = 0.0
            for usage in unbilled_usage:
                if usage.amount and float(usage.amount) > 0:
                    usage_item = InvoiceItem(
                        description=f"{usage.metric.replace('_', ' ').title()} usage",
                        quantity=1,
                        unit_price=float(usage.amount),
                        total=float(usage.amount),
                    )
                    invoice_items.append(usage_item)
                    usage_total += float(usage.amount)
            subtotal += usage_total

            invoice_number = f"INV-{int(datetime.utcnow().timestamp())}-{random.randint(1000,9999)}"
            invoice = Invoice(
                invoice_number=invoice_number,
                customer_id=customer.id if customer else None,
                subscription_id=sub.id,
                coupon_id=coupon_id,
                issued_at=datetime.utcnow(),
                due_date=c.due_date,
                subtotal=subtotal,
                tax=0,
                discount=discount_amount,
                total=max(0.0, subtotal - discount_amount),
                status='pending',
            )
            self.session.add(invoice)
            await self.session.commit()
            await self.session.refresh(invoice)

            if invoice_items:
                for item in invoice_items:
                    item.invoice_id = invoice.id
                    self.session.add(item)
                await self.session.commit()
                await self.session.refresh(invoice)

            if coupon_id:
                self.session.add(CouponRedemption(
                    coupon_id=coupon_id,
                    customer_id=customer.id if customer else None,
                    plan_id=plan.id if plan else None,
                    subscription_id=sub.id,
                    invoice_id=invoice.id,
                    discount_amount=discount_amount,
                ))
                await self.session.commit()

            for usage in unbilled_usage:
                await usage_repo.mark_as_billed(usage, str(invoice.id))

            # mark cycle invoiced
            c.invoiced = True
            self.session.add(c)
            await self.session.commit()
            processed += 1
        return processed

    async def run_billing_cycle(self):
        # combine generation and processing
        gen = await self.generate_billing_cycles()
        proc = await self.process_due_billing_cycles()
        return {'generated': gen, 'processed': proc}
