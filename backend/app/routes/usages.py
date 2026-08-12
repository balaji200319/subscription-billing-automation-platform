from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.services.usage_service import UsageService
from app.schemas.usage import UsageRecordCreate, UsageRecordOut
from app.core.deps import get_current_user, require_admin
from typing import Optional

router = APIRouter(prefix="/api/v1/usages", tags=["usages"])

async def get_db():
    async with async_session() as session:
        yield session

@router.post('', response_model=UsageRecordOut)
async def create_usage(payload: UsageRecordCreate, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = UsageService(session)
    try:
        usage = await svc.record_usage(
            payload.customer_id,
            payload.subscription_id,
            payload.metric,
            payload.quantity,
            payload.unit_price,
            payload.description,
            payload.recorded_at,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return usage

@router.get('', response_model=dict)
async def list_usage(
    page: int = Query(1, ge=1),
    size: int = Query(20, ge=1, le=100),
    customer_id: Optional[str] = Query(None),
    subscription_id: Optional[str] = Query(None),
    metric: Optional[str] = Query(None),
    billed: Optional[bool] = Query(None),
    session: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    svc = UsageService(session)
    result = await svc.list_usage(page=page, size=size, customer_id=customer_id, subscription_id=subscription_id, metric=metric, billed=billed)
    return result

@router.get('/summary', response_model=list[dict])
async def usage_summary(
    start: Optional[str] = Query(None),
    end: Optional[str] = Query(None),
    session: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin),
):
    svc = UsageService(session)
    return await svc.usage_summary(start=start, end=end)
