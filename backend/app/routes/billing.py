from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.services.billing_service import BillingService
from app.core.deps import get_current_user, require_admin
from typing import Optional

router = APIRouter(prefix="/api/v1/billing", tags=["billing"]) 

async def get_db():
    async with async_session() as session:
        yield session

@router.post('/run')
async def run_billing(session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = BillingService(session)
    res = await svc.run_billing_cycle()
    return res

@router.post('/enqueue')
async def enqueue_billing(session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    # enqueue celery task if available
    try:
        from app.billing_tasks import run_billing_cycle_task
        res = run_billing_cycle_task.apply_async()
        return {"status": "enqueued", "task_id": res.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.get('/status')
async def billing_status(session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    # simple report counts
    from app.models import BillingCycle
    from sqlalchemy import select, func
    res = await session.execute(select(func.count()).select_from(BillingCycle).where(BillingCycle.invoiced == False))
    pending = res.scalar_one()
    return {"pending_billing_cycles": pending}
