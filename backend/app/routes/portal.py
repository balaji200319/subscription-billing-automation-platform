from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.core.deps import get_current_user
from typing import Optional, List
from app.repositories.customer_repository import CustomerRepository
from app.repositories.plan_repository import PlanRepository
from app.services.subscription_service import SubscriptionService
from app.services.invoice_service import InvoiceService
from app.services.payment_service import PaymentService
from app.services.notification_service import NotificationService
from pydantic import BaseModel

router = APIRouter(prefix='/api/v1/portal', tags=['portal'])

async def get_db():
    async with async_session() as session:
        yield session

class ProfileUpdatePayload(BaseModel):
    name: Optional[str]
    phone: Optional[str]
    billing_address: Optional[str]
    shipping_address: Optional[str]
    country: Optional[str]
    tax_id: Optional[str]

class ChangePlanPayload(BaseModel):
    new_plan_id: str

@router.get('/profile')
async def get_profile(session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust:
        raise HTTPException(status_code=404, detail='customer profile not found')
    return {
        'id': str(cust.id), 'name': cust.name, 'email': cust.email, 'phone': cust.phone,
        'billing_address': cust.billing_address, 'shipping_address': cust.shipping_address,
        'country': cust.country, 'tax_id': cust.tax_id, 'status': cust.status
    }

@router.put('/profile')
async def update_profile(payload: ProfileUpdatePayload, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust:
        raise HTTPException(status_code=404, detail='customer profile not found')
    updated = await repo.update(cust, **payload.dict(exclude_unset=True))
    return {'id': str(updated.id)}

@router.get('/subscriptions')
async def list_subscriptions(session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust:
        raise HTTPException(status_code=404, detail='customer profile not found')
    svc = SubscriptionService(session)
    plan_repo = PlanRepository(session)
    items, total = await svc.list_subscriptions(page=1, size=100, customer_id=str(cust.id))
    out = []
    for s in items:
        plan_name = None
        if s.plan_id:
            plan = await plan_repo.get_by_id(s.plan_id)
            plan_name = plan.name if plan else None
        out.append({
            'id': str(s.id),
            'plan_id': str(s.plan_id) if s.plan_id else None,
            'plan_name': plan_name,
            'status': s.status,
            'trial_end': s.trial_end.isoformat() if s.trial_end else None,
            'start_date': s.start_date.isoformat() if s.start_date else None,
            'end_date': s.end_date.isoformat() if s.end_date else None,
        })
    return {'items': out, 'total': total}


@router.get('/subscriptions/{subscription_id}/proration-preview')
async def preview_subscription_proration(subscription_id: str, new_plan_id: str = Query(...), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    try:
        preview = await svc.preview_proration(subscription_id, new_plan_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return preview

@router.post('/subscriptions/{subscription_id}/cancel')
async def cancel_subscription(subscription_id: str, at_period_end: Optional[bool] = Query(False), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.cancel_subscription(subscription_id, at_period_end=at_period_end, actor_id=current_user.id)
    if not ok:
        raise HTTPException(status_code=400, detail='could not cancel')
    return {'status': 'cancelled' if not at_period_end else 'cancel_scheduled'}

@router.post('/subscriptions/{subscription_id}/resume')
async def resume_subscription(subscription_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.resume_subscription(subscription_id, actor_id=current_user.id)
    if not ok:
        raise HTTPException(status_code=400, detail='could not resume')
    return {'status': 'resumed'}

@router.post('/subscriptions/{subscription_id}/change-plan')
async def change_plan(subscription_id: str, payload: ChangePlanPayload, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.change_plan(subscription_id, payload.new_plan_id, actor_id=current_user.id)
    if not ok:
        raise HTTPException(status_code=400, detail='could not change plan')
    return {'status': 'plan_changed'}

@router.post('/subscriptions/{subscription_id}/upgrade')
async def upgrade_plan(subscription_id: str, payload: ChangePlanPayload, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.upgrade_plan(subscription_id, payload.new_plan_id, actor_id=current_user.id)
    if not ok:
        raise HTTPException(status_code=400, detail='could not upgrade')
    return {'status': 'upgraded'}

@router.post('/subscriptions/{subscription_id}/downgrade')
async def downgrade_plan(subscription_id: str, payload: ChangePlanPayload, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.downgrade_plan(subscription_id, payload.new_plan_id, actor_id=current_user.id)
    if not ok:
        raise HTTPException(status_code=400, detail='could not downgrade')
    return {'status': 'downgraded'}

@router.get('/invoices')
async def list_invoices(session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust:
        raise HTTPException(status_code=404, detail='customer profile not found')
    inv_svc = InvoiceService(session)
    repo_inv = inv_svc.repo
    items = await repo_inv.list(customer_id=str(cust.id), limit=100, offset=0)
    out = []
    for i in items:
        out.append({'id': str(i.id), 'invoice_number': i.invoice_number, 'issued_at': i.issued_at.isoformat() if i.issued_at else None, 'total': float(i.total), 'status': i.status})
    return out

@router.get('/invoices/{invoice_id}/download')
async def download_invoice(invoice_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    inv_svc = InvoiceService(session)
    # ensure invoice belongs to current customer
    inv = await inv_svc.repo.get_by_id(invoice_id)
    if not inv:
        raise HTTPException(status_code=404, detail='invoice not found')
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust or (inv.customer_id and str(inv.customer_id) != str(cust.id)):
        raise HTTPException(status_code=403, detail='forbidden')
    url = await inv_svc.generate_pdf_and_upload(invoice_id)
    return {'download_url': url}

@router.get('/payments')
async def list_payments(session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust:
        raise HTTPException(status_code=404, detail='customer profile not found')
    from app.repositories.payment_repository import PaymentRepository
    pay_repo = PaymentRepository(session)
    payments = await pay_repo.list_by_customer(str(cust.id))
    out = []
    for p in payments:
        out.append({'id': str(p.id), 'amount': float(p.amount), 'currency': p.currency, 'status': p.status, 'created_at': p.created_at.isoformat() if p.created_at else None})
    return out

@router.post('/payment-methods')
async def create_payment_method(payload: dict, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    # payload: provider, token, optional card_meta
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust:
        raise HTTPException(status_code=404, detail='customer profile not found')
    svc = PaymentService(session)
    created = await svc.create_payment_method_for_customer(str(cust.id), payload.get('provider'), payload.get('token'), card_meta=payload.get('card_meta', {}), is_default=payload.get('is_default', False))
    return {'id': str(created.id)}

@router.get('/payment-methods')
async def list_payment_methods(session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust:
        raise HTTPException(status_code=404, detail='customer profile not found')
    svc = PaymentService(session)
    methods = await svc.list_payment_methods(str(cust.id))
    out = []
    for m in methods:
        out.append({'id': str(m.id), 'provider': m.provider, 'last4': m.last4, 'brand': m.card_brand, 'is_default': m.is_default})
    return out

@router.post('/payment-methods/{method_id}/default')
async def set_default_method(method_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    from app.repositories.payment_repository import PaymentRepository
    pay_repo = PaymentRepository(session)
    method = await pay_repo.get_payment_method(method_id)
    if not method:
        raise HTTPException(status_code=404, detail='method not found')
    # ensure owner
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust or str(method.customer_id) != str(cust.id):
        raise HTTPException(status_code=403, detail='forbidden')
    updated = await pay_repo.set_default_method(method)
    return {'id': str(updated.id), 'is_default': updated.is_default}

@router.get('/notifications')
async def portal_notifications(limit: int = Query(50), offset: int = Query(0), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    svc = NotificationService(session)
    items = await svc.list_notifications(user_id=None, customer_id=str(cust.id), unread_only=False, limit=limit, offset=offset)
    out = []
    for n in items:
        out.append({'id': str(n.id), 'type': n.type, 'payload': n.payload, 'read': n.read, 'created_at': n.created_at.isoformat() if n.created_at else None})
    return out

@router.get('/billing-history')
async def billing_history(session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    repo = CustomerRepository(session)
    cust = await repo.get_by_email(current_user.email)
    if not cust:
        raise HTTPException(status_code=404, detail='customer profile not found')
    # get subscriptions and billing cycles
    from app.repositories.subscription_repository import SubscriptionRepository
    sub_repo = SubscriptionRepository(session)
    subs, _ = await sub_repo.list(page=1, size=100, customer_id=str(cust.id))
    history = []
    for s in subs:
        cycles = s.billing_cycles
        for c in cycles:
            history.append({'subscription_id': str(s.id), 'period_start': c.period_start.isoformat() if c.period_start else None, 'period_end': c.period_end.isoformat() if c.period_end else None, 'due_date': c.due_date.isoformat() if c.due_date else None, 'invoiced': c.invoiced})
    return history
