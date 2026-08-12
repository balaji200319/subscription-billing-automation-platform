from app.celery_app import celery_app
import asyncio
from app.db.session import async_session
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import EmailLog
from app.core.email_utils import send_simple_email
from app.core.config import settings

@celery_app.task(name='send_email_task')
def send_email_task(email_log_id: str):
    async def _run():
        async with async_session() as session:
            res = {'status': 'failed'}
            try:
                el = await session.get(EmailLog, email_log_id)
                if not el:
                    return {'status': 'not_found'}
                # attempt sending
                try:
                    # attempt to send HTML-aware email: body contains HTML
                    try:
                        
                        from app.core.email_utils import send_simple_email
                        send_simple_email(el.to, el.subject or '', None, html_body=el.body or '')
                    except Exception:
                        # fallback to plain text send
                        from app.core.email_utils import send_simple_email
                        send_simple_email(el.to, el.subject or '', el.body or '')
                    el.status = 'sent'
                    from datetime import datetime
                    el.sent_at = datetime.utcnow()
                    session.add(el)
                    await session.commit()
                    res = {'status': 'sent', 'email_log_id': str(el.id)}
                except Exception as e:
                    el.status = 'failed'
                    session.add(el)
                    await session.commit()
                    res = {'status': 'failed', 'error': str(e)}
            except Exception as outer:
                return {'status': 'error', 'error': str(outer)}
            return res
    try:
        return asyncio.run(_run())
    except Exception as e:
        return {'status': 'error', 'msg': str(e)}

@celery_app.task(name='send_sms_task')
def send_sms_task(to: str, body: str):
    # best-effort background SMS sending using Twilio if configured
    try:
        from app.services.notification_gateways import SMSGatewayAdapter
        from app.core.config import settings
        adapter = SMSGatewayAdapter({'twilio_sid': getattr(settings, 'TWILIO_SID', None), 'twilio_token': getattr(settings, 'TWILIO_TOKEN', None), 'twilio_from': getattr(settings, 'TWILIO_FROM', None)})
        res = adapter.send_sms(to, body)
        return {'status': 'sent', 'result': res}
    except Exception as e:
        return {'status': 'failed', 'error': str(e)}

@celery_app.task(name='send_push_task')
def send_push_task(device_token: str, title: str, body: str, data: dict):
    try:
        from app.services.notification_gateways import PushGatewayAdapter
        adapter = PushGatewayAdapter({})
        res = adapter.send_push(device_token, title, body, data)
        return {'status': 'sent', 'result': res}
    except Exception as e:
        return {'status': 'failed', 'error': str(e)}
