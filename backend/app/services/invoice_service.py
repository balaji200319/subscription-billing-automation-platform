from datetime import datetime
from typing import List, Optional
import random
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.customer_repository import CustomerRepository
from app.models import Invoice, InvoiceItem, Coupon, CouponRedemption
from app.core.pdf_utils import generate_invoice_pdf_bytes
from app.core.storage import upload_export, get_download_url
from app.core.config import settings
import os
import tempfile

class InvoiceService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = InvoiceRepository(session)
        self.sub_repo = SubscriptionRepository(session)
        self.plan_repo = PlanRepository(session)
        self.customer_repo = CustomerRepository(session)

    def _generate_invoice_number(self) -> str:
        # YYYYMMDD-<random>
        return f"INV-{datetime.utcnow().strftime('%Y%m%d')}-{random.randint(1000,9999)}"

    async def create_invoice(self, customer_id: Optional[str], subscription_id: Optional[str], items: List[dict], due_date: Optional[datetime]=None, status: str='pending') -> Invoice:
        invoice_number = self._generate_invoice_number()
        subtotal = 0
        inv_items = []
        for it in items:
            q = int(it.get('quantity', 1))
            unit = float(it.get('unit_price', 0))
            total = q * unit
            subtotal += total
            inv_items.append(InvoiceItem(description=it.get('description','Item'), quantity=q, unit_price=unit, total=total))
        tax = float(0)
        discount = float(0)
        total = subtotal + tax - discount
        invoice = Invoice(invoice_number=invoice_number, customer_id=customer_id, subscription_id=subscription_id, issued_at=datetime.utcnow(), due_date=due_date, subtotal=subtotal, tax=tax, discount=discount, total=total, status=status)
        created = await self.repo.create(invoice)
        await self.repo.add_items(created, inv_items)
        return created

    async def _apply_coupon_to_subscription_invoice(self, sub, plan, invoice):
        if not sub.coupon_id or not plan:
            return invoice
        coupon = await self.session.get(Coupon, sub.coupon_id)
        if not coupon or not coupon.active:
            return invoice
        if coupon.expires_at and coupon.expires_at < datetime.utcnow():
            return invoice
        if coupon.customer_id and str(coupon.customer_id) != str(sub.customer_id):
            return invoice
        if coupon.plan_id and str(coupon.plan_id) != str(plan.id):
            return invoice
        total_redemptions = await self.session.execute(
            "SELECT COUNT(*) FROM coupon_redemptions WHERE coupon_id = :coupon_id",
            {'coupon_id': str(coupon.id)}
        )
        total_redemptions = int(total_redemptions.scalar_one() or 0)
        if coupon.max_redemptions is not None and total_redemptions >= coupon.max_redemptions:
            return invoice
        if coupon.max_redemptions_per_customer is not None:
            cust_count = await self.session.execute(
                "SELECT COUNT(*) FROM coupon_redemptions WHERE coupon_id = :coupon_id AND customer_id = :customer_id",
                {'coupon_id': str(coupon.id), 'customer_id': str(sub.customer_id)}
            )
            customer_redemptions = int(cust_count.scalar_one() or 0)
            if customer_redemptions >= coupon.max_redemptions_per_customer:
                return invoice
        if coupon.discount_type == 'percentage':
            discount_amount = float(invoice.subtotal) * float(coupon.discount_value) / 100.0
        else:
            discount_amount = float(min(invoice.subtotal, coupon.discount_value))
        invoice.discount = discount_amount
        invoice.total = max(0.0, invoice.subtotal + invoice.tax - discount_amount)
        invoice.coupon_id = coupon.id
        if not coupon.recurring:
            sub.coupon_id = None
            await self.sub_repo.update(sub)
        self.session.add(invoice)
        await self.session.commit()
        self.session.add(CouponRedemption(
            coupon_id=coupon.id,
            customer_id=sub.customer_id,
            plan_id=plan.id,
            subscription_id=sub.id,
            invoice_id=invoice.id,
            discount_amount=discount_amount,
        ))
        await self.session.commit()
        return invoice

    async def create_invoice_for_subscription(self, subscription_id: str) -> Invoice:
        sub = await self.sub_repo.get_by_id(subscription_id)
        if not sub:
            raise ValueError('subscription not found')
        plan = await self.plan_repo.get_by_id(sub.plan_id) if sub.plan_id else None
        items = []
        if plan:
            items.append({'description': f"Subscription: {plan.name}", 'quantity': 1, 'unit_price': float(plan.price)})
        due_date = None
        # due_date as end of billing cycle if recent billing cycle exists
        invoice = await self.create_invoice(sub.customer_id, sub.id, items, due_date=due_date)
        invoice = await self._apply_coupon_to_subscription_invoice(sub, plan, invoice)
        return invoice

    async def generate_pdf_and_upload(self, invoice_id: str) -> str:
        inv = await self.repo.get_by_id(invoice_id)
        if not inv:
            raise ValueError('invoice not found')
        # load items and customer
        items = inv.items
        customer = None
        if inv.customer_id:
            customer = await self.customer_repo.get_by_id(inv.customer_id)
        pdf_bytes = generate_invoice_pdf_bytes(inv, items, customer=customer)
        # write to temp file and use storage.upload_export
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix='.pdf')
        try:
            tmp.write(pdf_bytes)
            tmp.flush()
            tmp.close()
            dest_key = f"invoices/{inv.invoice_number}.pdf"
            uploaded_key = upload_export(tmp.name, dest_key)
            url = get_download_url(uploaded_key)
            return url
        finally:
            try:
                os.unlink(tmp.name)
            except Exception:
                pass

    async def send_invoice_email(self, invoice_id: str, to_email: Optional[str]=None, subject: Optional[str]=None, body: Optional[str]=None) -> dict:
        # Lazy: use settings to send basic email via smtplib if configured, else just log EmailLog
        from app.repositories.customer_repository import CustomerRepository
        from app.models import EmailLog
        cust = None
        inv = await self.repo.get_by_id(invoice_id)
        if inv and inv.customer_id:
            cust = await self.customer_repo.get_by_id(inv.customer_id)
        dest = to_email or (cust.email if cust else None)
        if not dest:
            raise ValueError('no destination email')
        # ensure pdf is available
        url = await self.generate_pdf_and_upload(invoice_id)
        # prepare email log
        msg = body or f"Your invoice {inv.invoice_number} is available: {url}"
        log = EmailLog(to=dest, subject=subject or f"Invoice {inv.invoice_number}", body=msg, status='pending')
        self.session.add(log)
        await self.session.commit()
        await self.session.refresh(log)
        # attempt sending via SMTP if SMTP settings exist
        try:
            from app.core.email_utils import send_simple_email
            send_simple_email(dest, subject or f"Invoice {inv.invoice_number}", msg)
            log.status = 'sent'
            log.sent_at = datetime.utcnow()
            self.session.add(log)
            await self.session.commit()
        except Exception:
            # leave as pending
            pass
        return {'email_log_id': str(log.id), 'sent': log.status == 'sent'}
