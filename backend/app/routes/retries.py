from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.core.deps import require_admin
from app.services.retry_service import RetryService

router = APIRouter(prefix='/api/v1/retries', tags=['retries'])

async def get_db():
    async with async_session() as session:
        yield session

@router.post('/process')
async def process_retries(session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = RetryService(session)
    res = await svc.process_due_retries()
    return res

@router.post('/enqueue')
async def enqueue_retries(current_user = Depends(require_admin)):
    try:
        from app.payment_retry_tasks import process_payment_retries
        res = process_payment_retries.apply_async()
        return {"status": "enqueued", "task_id": res.id}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
