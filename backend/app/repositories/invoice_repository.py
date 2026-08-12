from typing import List, Optional
from uuid import UUID
from sqlalchemy import select, and_, or_
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Invoice, InvoiceItem

class InvoiceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, invoice: Invoice) -> Invoice:
        self.session.add(invoice)
        await self.session.commit()
        await self.session.refresh(invoice)
        return invoice

    async def get_by_id(self, invoice_id: str | UUID) -> Optional[Invoice]:
        try:
            invoice_id = UUID(str(invoice_id))
        except (ValueError, TypeError):
            pass
        q = select(Invoice).where(Invoice.id == invoice_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def get_by_number(self, invoice_number: str) -> Optional[Invoice]:
        q = select(Invoice).where(Invoice.invoice_number == invoice_number)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def list(self, status: Optional[str]=None, customer_id: Optional[str]=None, start: Optional[str]=None, end: Optional[str]=None, limit: int=100, offset: int=0) -> List[Invoice]:
        q = select(Invoice)
        conds = []
        if status:
            conds.append(Invoice.status == status)
        if customer_id:
            try:
                customer_id = UUID(str(customer_id))
            except (ValueError, TypeError):
                pass
            conds.append(Invoice.customer_id == customer_id)
        if start:
            conds.append(Invoice.issued_at >= start)
        if end:
            conds.append(Invoice.issued_at <= end)
        if conds:
            q = q.where(*conds)
        q = q.limit(limit).offset(offset)
        res = await self.session.execute(q)
        return res.scalars().all()

    async def add_items(self, invoice: Invoice, items: List[InvoiceItem]):
        for it in items:
            it.invoice_id = invoice.id
            self.session.add(it)
        await self.session.commit()
        await self.session.refresh(invoice)
        return invoice

    async def mark_paid(self, invoice: Invoice):
        invoice.status = 'paid'
        self.session.add(invoice)
        await self.session.commit()
        await self.session.refresh(invoice)
        return invoice

    async def mark_cancelled(self, invoice: Invoice):
        invoice.status = 'cancelled'
        self.session.add(invoice)
        await self.session.commit()
        await self.session.refresh(invoice)
        return invoice
