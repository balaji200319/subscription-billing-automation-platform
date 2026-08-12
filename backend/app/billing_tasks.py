from app.celery_app import celery_app
import asyncio
from app.db.session import async_session
from app.services.billing_service import BillingService

@celery_app.task(name='run_billing_cycle_task')
def run_billing_cycle_task():
    async def _run():
        async with async_session() as session:
            svc = BillingService(session)
            res = await svc.run_billing_cycle()
            return res
    try:
        return asyncio.run(_run())
    except Exception as e:
        return {'status': 'error', 'msg': str(e)}
