from datetime import datetime, timedelta
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.payment_repository import PaymentRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.customer_repository import CustomerRepository
from app.services.payment_service import PaymentService
from app.models import Notification, EmailLog

RETRY_SCHEDULE_DAYS = [1, 3, 5, 7]  # day offsets after initial failure

class RetryService:
    def __init__(self, session: AsyncSession, gateway_config: dict = None):
        self.session = session
        self.payment_repo = PaymentRepository(session)
        self.invoice_repo = InvoiceRepository(session)
        self.sub_repo = SubscriptionRepository(session)
        self.customer_repo = CustomerRepository(session)
        self.payment_service = PaymentService(session, config=gateway_config or {})

    async def process_due_retries(self) -> dict:
        now = datetime.utcnow()
        due = await self.payment_repo.get_due_retries(now)
        processed = 0
        results = []
        for retry in due:
            processed += 1
            try:
                p = await self.payment_repo.get_by_id(retry.payment_id)
                if not p:
                    await self.payment_repo.increment_retry(retry, next_attempt_at=now + timedelta(days=RETRY_SCHEDULE_DAYS[0]), status='failed')
                    results.append({'retry_id': str(retry.id), 'status': 'payment_not_found'})
                    continue
                inv = None
                if p.invoice_id:
                    inv = await self.invoice_repo.get_by_id(p.invoice_id)
                customer_id = inv.customer_id if inv else None
                methods = []
                if customer_id:
                    methods = await self.payment_repo.list_payment_methods(customer_id)
                default_method = None
                for m in methods:
                    if m.is_default:
                        default_method = m
                        break
                if default_method is None and methods:
                    default_method = methods[0]

                if not default_method:
                    # no saved method, schedule next or fail
                    attempt = retry.attempt
                    if attempt >= len(RETRY_SCHEDULE_DAYS):
                        # mark failed and cancel subscription if present
                        await self.payment_repo.increment_retry(retry, next_attempt_at=None, status='failed')
                        if inv and inv.subscription_id:
                            sub = await self.sub_repo.get_by_id(inv.subscription_id)
                            if sub:
                                await self.sub_repo.update(sub, status='cancelled', end_date=datetime.utcnow())
                                # notify customer
                                note = Notification(user_id=None, customer_id=customer_id, type='subscription_cancelled', payload=f'Subscription {sub.id} cancelled after payment retries exhausted')
                                self.session.add(note)
                                await self.session.commit()
                        results.append({'retry_id': str(retry.id), 'status': 'no_method_cancelled'})
                    else:
                        # schedule next
                        next_in_days = RETRY_SCHEDULE_DAYS[attempt]
                        next_dt = datetime.utcnow() + timedelta(days=next_in_days)
                        await self.payment_repo.increment_retry(retry, next_attempt_at=next_dt, status='scheduled')
                        results.append({'retry_id': str(retry.id), 'status': 'rescheduled_no_method', 'next': next_dt.isoformat()})
                    continue

                # attempt charge
                try:
                    charge_res = await self.payment_service.charge_using_saved_method(customer_id, str(default_method.id), float(inv.total if inv else p.amount), currency=(inv and 'USD') or p.currency, description=f'Retry charge for invoice {inv.invoice_number if inv else p.invoice_id}')
                    # on success, mark invoice paid
                    if inv:
                        await self.invoice_repo.mark_paid(inv)
                    await self.payment_repo.mark_retry_succeeded(retry)
                    results.append({'retry_id': str(retry.id), 'status': 'succeeded', 'charge': charge_res})
                    # notify
                    note = Notification(user_id=None, customer_id=customer_id, type='payment_succeeded', payload=f'Payment succeeded for invoice {inv.invoice_number if inv else ""}')
                    self.session.add(note)
                    await self.session.commit()
                except Exception as e:
                    # treat as failure and schedule next or cancel
                    attempt = retry.attempt
                    if attempt >= len(RETRY_SCHEDULE_DAYS):
                        await self.payment_repo.increment_retry(retry, next_attempt_at=None, status='failed')
                        if inv and inv.subscription_id:
                            sub = await self.sub_repo.get_by_id(inv.subscription_id)
                            if sub:
                                await self.sub_repo.update(sub, status='cancelled', end_date=datetime.utcnow())
                                note = Notification(user_id=None, customer_id=customer_id, type='subscription_cancelled', payload=f'Subscription {sub.id} cancelled after payment retries exhausted')
                                self.session.add(note)
                                await self.session.commit()
                        results.append({'retry_id': str(retry.id), 'status': 'failed_final', 'error': str(e)})
                    else:
                        next_in_days = RETRY_SCHEDULE_DAYS[attempt]
                        next_dt = datetime.utcnow() + timedelta(days=next_in_days)
                        await self.payment_repo.increment_retry(retry, next_attempt_at=next_dt, status='scheduled')
                        results.append({'retry_id': str(retry.id), 'status': 'rescheduled', 'next': next_dt.isoformat(), 'error': str(e)})
            except Exception as outer_e:
                results.append({'retry_id': str(getattr(retry, 'id', 'unknown')), 'status': 'error', 'error': str(outer_e)})
        return {'processed': processed, 'results': results}
