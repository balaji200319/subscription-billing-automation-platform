from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.services.subscription_service import SubscriptionService
from typing import Optional

from app.core.deps import get_current_user, require_admin

router = APIRouter(prefix="/api/v1/subscriptions", tags=["subscriptions"]) 

async def get_db():
    async with async_session() as session:
        yield session

@router.post('', response_model=dict)
async def create_subscription(payload: dict, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    customer_id = payload.get('customer_id')
    plan_id = payload.get('plan_id')
    trial_days = payload.get('trial_days', 0)
    coupon_code = payload.get('coupon_code')
    svc = SubscriptionService(session)
    try:
        sub = await svc.create_subscription(customer_id, plan_id, trial_days, coupon_code=coupon_code)
        await svc._write_audit(str(current_user.id), 'create_subscription_called', f'customer:{customer_id}', f'plan:{plan_id} coupon:{coupon_code or "none"}')
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return sub

@router.get('', response_model=dict)
async def list_subscriptions(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100), customer_id: Optional[str] = Query(None), status: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    items, total = await svc.list_subscriptions(page=page, size=size, customer_id=customer_id, status=status)
    return {"items": items, "total": total, "page": page, "size": size}

@router.get('/{subscription_id}', response_model=dict)
async def get_subscription(subscription_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    s = await svc.get_subscription(subscription_id)
    if not s:
        raise HTTPException(status_code=404, detail='Subscription not found')
    return s

@router.post('/{subscription_id}/cancel')
async def cancel_subscription(subscription_id: str, at_period_end: Optional[bool] = Query(False), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.cancel_subscription(subscription_id, at_period_end=at_period_end, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Subscription not found')
    return {"msg": "cancelled"}

@router.post('/{subscription_id}/resume')
async def resume_subscription(subscription_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.resume_subscription(subscription_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Subscription not found or not resumable')
    return {"msg": "resumed"}

@router.post('/{subscription_id}/pause')
async def pause_subscription(subscription_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.pause_subscription(subscription_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Subscription not found')
    return {"msg": "paused"}

@router.get('/{subscription_id}/proration-preview')
async def proration_preview(subscription_id: str, plan_id: str = Query(...), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    try:
        preview = await svc.preview_proration(subscription_id, plan_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return preview


@router.post('/{subscription_id}/change-plan')
async def change_plan(subscription_id: str, payload: dict, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    new_plan_id = payload.get('plan_id')
    svc = SubscriptionService(session)
    ok = await svc.change_plan(subscription_id, new_plan_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=400, detail='Change plan failed')
    return {"msg": "plan updated"}


@router.post('/{subscription_id}/upgrade')
async def upgrade_subscription(subscription_id: str, payload: dict, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    new_plan_id = payload.get('plan_id')
    svc = SubscriptionService(session)
    ok = await svc.upgrade_plan(subscription_id, new_plan_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=400, detail='Upgrade failed')
    return {"msg": "upgraded"}


@router.post('/{subscription_id}/downgrade')
async def downgrade_subscription(subscription_id: str, payload: dict, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    new_plan_id = payload.get('plan_id')
    svc = SubscriptionService(session)
    ok = await svc.downgrade_plan(subscription_id, new_plan_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=400, detail='Downgrade failed')
    return {"msg": "downgraded"}


@router.post('/{subscription_id}/set-cancel-at-period-end')
async def set_cancel_at_period_end(subscription_id: str, payload: dict, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    flag = payload.get('flag', True)
    svc = SubscriptionService(session)
    ok = await svc.set_cancel_at_period_end(subscription_id, flag=bool(flag), actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Subscription not found')
    return {"msg": "updated"}


@router.post('/{subscription_id}/manual-renew')
async def manual_renew(subscription_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = SubscriptionService(session)
    ok = await svc.manual_renew(subscription_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Subscription not found')
    return {"msg": "renewed"}


@router.get('/{subscription_id}/history')
async def subscription_history(subscription_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    # return AuditLog entries related to this subscription
    from app.models import AuditLog
    from sqlalchemy import select, desc
    res = await session.execute(select(AuditLog).where(AuditLog.resource == f'subscription:{subscription_id}').order_by(desc(AuditLog.created_at)))
    entries = res.scalars().all()
    return entries