from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from typing import Optional, List
from app.core.deps import get_current_user, require_admin
from app.services.invoice_service import InvoiceService
from pydantic import BaseModel
from datetime import datetime

router = APIRouter(prefix="/api/v1/invoices", tags=["invoices"]) 

async def get_db():
    async with async_session() as session:
        yield session

class InvoiceCreateItem(BaseModel):
    description: str
    quantity: int = 1
    unit_price: float

class InvoiceCreatePayload(BaseModel):
    customer_id: Optional[str]
    subscription_id: Optional[str]
    items: List[InvoiceCreateItem]
    due_date: Optional[datetime]

@router.post('/', response_model=dict)
async def create_invoice(payload: InvoiceCreatePayload, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = InvoiceService(session)
    try:
        inv = await svc.create_invoice(payload.customer_id, payload.subscription_id, [i.dict() for i in payload.items], due_date=payload.due_date)
        return {"id": str(inv.id), "invoice_number": inv.invoice_number}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post('/from-subscription/{subscription_id}', response_model=dict)
async def create_from_subscription(subscription_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = InvoiceService(session)
    try:
        inv = await svc.create_invoice_for_subscription(subscription_id)
        return {"id": str(inv.id), "invoice_number": inv.invoice_number}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get('/', response_model=list)
async def list_invoices(status: Optional[str] = Query(None), customer_id: Optional[str]=Query(None), limit: int=Query(50), offset: int=Query(0), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = InvoiceService(session)
    repo = svc.repo
    items = await repo.list(status=status, customer_id=customer_id, limit=limit, offset=offset)
    out = []
    for i in items:
        out.append({
            "id": str(i.id),
            "invoice_number": i.invoice_number,
            "customer_id": str(i.customer_id) if i.customer_id else None,
            "issued_at": i.issued_at.isoformat() if i.issued_at else None,
            "due_date": i.due_date.isoformat() if i.due_date else None,
            "total": float(i.total),
            "status": i.status
        })
    return out

@router.get('/{invoice_id}', response_model=dict)
async def get_invoice(invoice_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = InvoiceService(session)
    inv = await svc.repo.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail='invoice not found')
    items = []
    for it in inv.items:
        items.append({"description": it.description, "quantity": it.quantity, "unit_price": float(it.unit_price), "total": float(it.total)})
    return {"id": str(inv.id), "invoice_number": inv.invoice_number, "customer_id": str(inv.customer_id) if inv.customer_id else None, "items": items, "subtotal": float(inv.subtotal), "tax": float(inv.tax), "discount": float(inv.discount), "total": float(inv.total), "status": inv.status}

@router.get('/{invoice_id}/download')
async def download_invoice(invoice_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = InvoiceService(session)
    try:
        url = await svc.generate_pdf_and_upload(invoice_id)
        return {"download_url": url}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get('/{invoice_id}/preview')
async def preview_invoice(invoice_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    # return PDF bytes inline
    svc = InvoiceService(session)
    inv = await svc.repo.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail='invoice not found')
    pdf_bytes = generate_inline_pdf_bytes = None
    try:
        from app.core.pdf_utils import generate_invoice_pdf_bytes
        customer = None
        if inv.customer_id:
            customer = await svc.customer_repo.get_by_id(inv.customer_id)
        pdf_bytes = generate_invoice_pdf_bytes(inv, inv.items, customer=customer)
        return Response(content=pdf_bytes, media_type='application/pdf')
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post('/{invoice_id}/mark-paid')
async def mark_paid(invoice_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = InvoiceService(session)
    inv = await svc.repo.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail='invoice not found')
    updated = await svc.repo.mark_paid(inv)
    return {"id": str(updated.id), "status": updated.status}

@router.post('/{invoice_id}/cancel')
async def cancel_invoice(invoice_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = InvoiceService(session)
    inv = await svc.repo.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail='invoice not found')
    updated = await svc.repo.mark_cancelled(inv)
    return {"id": str(updated.id), "status": updated.status}

@router.post('/{invoice_id}/send-email')
async def send_invoice_email(invoice_id: str, to_email: Optional[str]=None, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = InvoiceService(session)
    try:
        res = await svc.send_invoice_email(invoice_id, to_email=to_email)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
