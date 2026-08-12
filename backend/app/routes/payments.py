from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.core.deps import get_current_user, require_admin
from app.services.payment_service import PaymentService
from pydantic import BaseModel
from typing import Optional, List

router = APIRouter(prefix="/api/v1/payments", tags=["payments"]) 

async def get_db():
    async with async_session() as session:
        yield session

class ChargeRequest(BaseModel):
    customer_id: Optional[str]
    payment_method_id: Optional[str]
    amount: float
    currency: Optional[str] = 'USD'
    description: Optional[str]

class RefundRequest(BaseModel):
    amount: Optional[float]

class PaymentMethodCreate(BaseModel):
    customer_id: str
    provider: str
    token: str
    card_brand: Optional[str]
    last4: Optional[str]
    exp_month: Optional[int]
    exp_year: Optional[int]
    is_default: Optional[bool] = False

@router.post('/charge')
async def charge(req: ChargeRequest, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = PaymentService(session)
    try:
        if req.payment_method_id:
            res = await svc.charge_using_saved_method(req.customer_id, req.payment_method_id, req.amount, currency=req.currency, description=req.description)
            return res
        raise HTTPException(status_code=400, detail='payment_method_id required for now')
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post('/{payment_id}/refund')
async def refund(payment_id: str, req: RefundRequest, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = PaymentService(session)
    try:
        res = await svc.refund_payment(payment_id, amount=req.amount)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.post('/methods')
async def create_method(payload: PaymentMethodCreate, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = PaymentService(session)
    try:
        created = await svc.create_payment_method_for_customer(payload.customer_id, payload.provider, payload.token, card_meta={'brand': payload.card_brand, 'last4': payload.last4, 'exp_month': payload.exp_month, 'exp_year': payload.exp_year}, is_default=payload.is_default)
        return {"id": str(created.id)}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get('/methods/{customer_id}')
async def list_methods(customer_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = PaymentService(session)
    methods = await svc.list_payment_methods(customer_id)
    out = []
    for m in methods:
        out.append({"id": str(m.id), "provider": m.provider, "last4": m.last4, "brand": m.card_brand, "is_default": m.is_default})
    return out

@router.post('/webhook/{provider}')
async def webhook(provider: str, request: Request, session: AsyncSession = Depends(get_db)):
    body = await request.body()
    headers = {k.lower(): v for k,v in request.headers.items()}
    svc = PaymentService(session)
    try:
        res = await svc.handle_webhook_event(provider, body, headers)
        return res
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
