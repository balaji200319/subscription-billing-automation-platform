from app.celery_app import celery_app
import asyncio
from app.db.session import async_session
from app.services.subscription_service import SubscriptionService

@celery_app.task(name='run_subscription_maintenance')
def run_subscription_maintenance():
    async def _run():
        async with async_session() as session:
            svc = SubscriptionService(session)
            # expire trials and handle cancel_at_period_end cleanup
            await svc.expire_trials()
            # additional maintenance: cancel subscriptions marked cancel_at_period_end whose billing cycle ended
            # simple SQL for cancel_at_period_end
            await session.execute("""
                UPDATE subscriptions SET status='cancelled', end_date = now() WHERE cancel_at_period_end = true AND status = 'active' AND (end_date IS NULL OR end_date <= now())
            """)
            await session.commit()
            return {'status': 'ok'}
    try:
        return asyncio.run(_run())
    except Exception as e:
        return {'status': 'error', 'msg': str(e)}
