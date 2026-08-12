from app.celery_app import celery_app
import asyncio
from app.db.session import async_session
from app.services.retry_service import RetryService

@celery_app.task(name='process_payment_retries')
def process_payment_retries():
    async def _run():
        async with async_session() as session:
            svc = RetryService(session)
            res = await svc.process_due_retries()
            return res
    try:
        return asyncio.run(_run())
    except Exception as e:
        return {'status': 'error', 'msg': str(e)}
