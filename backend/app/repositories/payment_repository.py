from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Payment, PaymentMethod, PaymentRetry
from datetime import datetime

class PaymentRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_payment(self, payment: Payment) -> Payment:
        self.session.add(payment)
        await self.session.commit()
        await self.session.refresh(payment)
        return payment

    async def get_by_id(self, payment_id: str) -> Optional[Payment]:
        q = select(Payment).where(Payment.id == payment_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def update(self, payment: Payment) -> Payment:
        self.session.add(payment)
        await self.session.commit()
        await self.session.refresh(payment)
        return payment

    async def list_by_invoice(self, invoice_id: str) -> List[Payment]:
        q = select(Payment).where(Payment.invoice_id == invoice_id)
        res = await self.session.execute(q)
        return res.scalars().all()

    # Payment methods
    async def create_payment_method(self, method: PaymentMethod) -> PaymentMethod:
        # if is_default, unset others
        if method.is_default:
            q = select(PaymentMethod).where(PaymentMethod.customer_id == method.customer_id)
            res = await self.session.execute(q)
            existing = res.scalars().all()
            for e in existing:
                if e.is_default:
                    e.is_default = False
                    self.session.add(e)
        self.session.add(method)
        await self.session.commit()
        await self.session.refresh(method)
        return method

    async def get_payment_method(self, method_id: str) -> Optional[PaymentMethod]:
        q = select(PaymentMethod).where(PaymentMethod.id == method_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def list_payment_methods(self, customer_id: str) -> List[PaymentMethod]:
        q = select(PaymentMethod).where(PaymentMethod.customer_id == customer_id)
        res = await self.session.execute(q)
        return res.scalars().all()

    async def delete_payment_method(self, method: PaymentMethod):
        await self.session.delete(method)
        await self.session.commit()
        return True

    # Payment retries
    async def create_payment_retry(self, payment_id: str, attempt: int, next_attempt_at: datetime, status: str = 'scheduled') -> PaymentRetry:
        pr = PaymentRetry(payment_id=payment_id, attempt=attempt, next_attempt_at=next_attempt_at, status=status)
        self.session.add(pr)
        await self.session.commit()
        await self.session.refresh(pr)
        return pr

    async def get_due_retries(self, now) -> List[PaymentRetry]:
        q = select(PaymentRetry).where(PaymentRetry.status == 'scheduled', PaymentRetry.next_attempt_at <= now)
        res = await self.session.execute(q)
        return res.scalars().all()

    async def increment_retry(self, retry: PaymentRetry, next_attempt_at, status: str):
        retry.attempt = retry.attempt + 1
        retry.last_attempt_at = datetime.utcnow()
        retry.next_attempt_at = next_attempt_at
        retry.status = status
        self.session.add(retry)
        await self.session.commit()
        await self.session.refresh(retry)
        return retry

    async def mark_retry_succeeded(self, retry: PaymentRetry):
        retry.status = 'succeeded'
        retry.last_attempt_at = datetime.utcnow()
        self.session.add(retry)
        await self.session.commit()
        await self.session.refresh(retry)
        return retry

    async def list_retries_by_payment(self, payment_id: str) -> List[PaymentRetry]:
        q = select(PaymentRetry).where(PaymentRetry.payment_id == payment_id)
        res = await self.session.execute(q)
        return res.scalars().all()

    async def list_by_customer(self, customer_id: str):
        # list payments for a customer by joining invoices
        # use a raw SQL select to fetch payment ids then load ORM objects
        res = await self.session.execute(
            "SELECT p.id FROM payments p JOIN invoices i ON p.invoice_id = i.id WHERE i.customer_id = :cid ORDER BY p.created_at DESC",
            {'cid': customer_id}
        )
        rows = res.fetchall()
        # rows are Row objects; map to Payment by querying each id
        payments = []
        for r in rows:
            pid = r[0]
            pay = await self.get_by_id(str(pid))
            if pay:
                payments.append(pay)
        return payments

    async def set_default_method(self, method: PaymentMethod) -> PaymentMethod:
        # unset others for the customer
        q = select(PaymentMethod).where(PaymentMethod.customer_id == method.customer_id)
        res = await self.session.execute(q)
        existing = res.scalars().all()
        for e in existing:
            if e.id != method.id and e.is_default:
                e.is_default = False
                self.session.add(e)
        method.is_default = True
        self.session.add(method)
        await self.session.commit()
        await self.session.refresh(method)
        return method
