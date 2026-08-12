from app.celery_app import celery_app
import asyncio
from app.db.session import async_session
from app.services.invoice_service import InvoiceService
from app.repositories.invoice_repository import InvoiceRepository
from datetime import datetime

@celery_app.task(name='generate_and_send_pending_invoices')
def generate_and_send_pending_invoices():
    async def _run():
        async with async_session() as session:
            repo = InvoiceRepository(session)
            svc = InvoiceService(session)
            now = datetime.utcnow()
            # find pending invoices
            q = await session.execute("SELECT id FROM invoices WHERE status = 'pending' AND (due_date IS NULL OR due_date <= now())")
            rows = q.fetchall()
            results = []
            for r in rows:
                inv_id = str(r[0])
                try:
                    url = await svc.generate_pdf_and_upload(inv_id)
                    # optional: send invoice email
                    try:
                        await svc.send_invoice_email(inv_id)
                    except Exception:
                        pass
                    results.append({'invoice_id': inv_id, 'url': url})
                except Exception as e:
                    results.append({'invoice_id': inv_id, 'error': str(e)})
            return {'processed': len(rows), 'results': results}
    try:
        return asyncio.run(_run())
    except Exception as e:
        return {'status': 'error', 'msg': str(e)}
