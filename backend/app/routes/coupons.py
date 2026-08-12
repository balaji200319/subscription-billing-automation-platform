from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.services.coupon_service import CouponService
from app.schemas.coupon import CouponCreate, CouponOut, CouponUpdate, CouponRedemptionOut, CouponApply
from app.core.deps import get_current_user, require_admin
from typing import Optional, List

router = APIRouter(prefix="/api/v1/coupons", tags=["coupons"])

async def get_db():
    async with async_session() as session:
        yield session

@router.post('', response_model=CouponOut)
async def create_coupon(payload: CouponCreate, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CouponService(session)
    coupon = await svc.create_coupon(payload)
    return coupon

@router.get('', response_model=dict)
async def list_coupons(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    active: Optional[bool] = Query(None),
    customer_id: Optional[str] = Query(None),
    plan_id: Optional[str] = Query(None),
    sort: Optional[str] = Query(None),
    sort_by: str = Query('created_at'),
    sort_order: str = Query('desc'),
    session: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin),
):
    if sort:
        parts = sort.split(':')
        sort_by = parts[0] or sort_by
        if len(parts) > 1:
            sort_order = parts[1] if parts[1] in ('asc', 'desc') else sort_order
    svc = CouponService(session)
    items, total = await svc.list_coupons(page=page, size=size, search=search, active=active, customer_id=customer_id, plan_id=plan_id, sort_by=sort_by, sort_order=sort_order)
    return {"items": items, "total": total, "page": page, "size": size}

@router.get('/{coupon_id}', response_model=CouponOut)
async def get_coupon(coupon_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CouponService(session)
    coupon = await svc.get_coupon(coupon_id)
    if not coupon:
        raise HTTPException(status_code=404, detail='Coupon not found')
    return coupon

@router.put('/{coupon_id}', response_model=CouponOut)
async def update_coupon(coupon_id: str, payload: CouponUpdate, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CouponService(session)
    coupon = await svc.update_coupon(coupon_id, payload)
    if not coupon:
        raise HTTPException(status_code=404, detail='Coupon not found')
    return coupon

@router.delete('/{coupon_id}')
async def delete_coupon(coupon_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CouponService(session)
    ok = await svc.delete_coupon(coupon_id)
    if not ok:
        raise HTTPException(status_code=404, detail='Coupon not found')
    return {"msg": "deleted"}

@router.post('/{subscription_id}/apply', response_model=CouponOut)
async def apply_coupon(subscription_id: str, payload: CouponApply, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CouponService(session)
    try:
        coupon = await svc.apply_coupon_to_subscription(subscription_id, payload.coupon_code, actor_id=str(current_user.id))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return coupon

@router.get('/{coupon_id}/redemptions', response_model=List[CouponRedemptionOut])
async def coupon_redemptions(coupon_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CouponService(session)
    coupon = await svc.get_coupon(coupon_id)
    if not coupon:
        raise HTTPException(status_code=404, detail='Coupon not found')
    returns = await svc.get_redemptions(coupon_id)
    return returns
