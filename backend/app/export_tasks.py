import os
import asyncio
from app.celery_app import celery_app
from app.core.storage import upload_export
from app.services.customer_service import CustomerService
from app.core.config import settings
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker


@celery_app.task(name='export_customers_xlsx_task')
def export_customers_xlsx_task(filters: dict, actor_id: str = None):
    """Celery task wrapper to call async export_excel_to_file and upload result.

    This implementation creates a local async engine/session inside the task's
    event loop so it does not reuse any engine created in a different process
    or loop (prevents "Future attached to a different loop" errors).

    Returns a dict with {"status": "ok", "key": <download_key>} or {"status":"error","msg":...}
    """
    # Generate a temp filename
    timestamp = int(__import__('time').time())
    filename = f"customers_{timestamp}.xlsx"
    tmp_dir = '/tmp' if os.name != 'nt' else os.environ.get('TEMP', '.')
    dest = os.path.join(tmp_dir, filename)

    async def run_export():
        # create a local engine/sessionmaker inside the task's event loop
        database_url = str(getattr(settings, 'DATABASE_URL'))
        engine = create_async_engine(database_url, echo=False, future=True)
        SessionLocal = async_sessionmaker(engine, expire_on_commit=False)
        try:
            async with SessionLocal() as session:
                svc = CustomerService(session)
                await svc.export_excel_to_file(filters, dest, actor_id=actor_id)
        finally:
            try:
                await engine.dispose()
            except Exception:
                pass

    try:
        asyncio.run(run_export())
    except Exception as e:
        return {"status": "error", "msg": str(e)}

    # upload to storage (S3 or local)
    try:
        key = upload_export(dest, filename)
    except Exception as e:
        return {"status": "error", "msg": f"upload failed: {str(e)}"}

    return {"status": "ok", "key": key}
