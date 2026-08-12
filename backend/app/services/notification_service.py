from typing import Optional, Dict, Any, List
from datetime import datetime
from app.repositories.notification_repository import NotificationRepository
from app.repositories.customer_repository import CustomerRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.repositories.payment_repository import PaymentRepository
from app.core.deps import get_current_user
from app.core.config import settings
from app.models import Notification, EmailLog
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.email_utils import send_simple_email
from app.core.storage import get_download_url
from app.celery_app import celery_app
from app.services.notification_gateways import SMSGatewayAdapter, PushGatewayAdapter

class NotificationService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.repo = NotificationRepository(session)
        self.customer_repo = CustomerRepository(session)
        self.invoice_repo = InvoiceRepository(session)
        self.payment_repo = PaymentRepository(session)
        # gateways
        self.sms_adapter = SMSGatewayAdapter({'twilio_sid': getattr(settings, 'TWILIO_SID', None), 'twilio_token': getattr(settings, 'TWILIO_TOKEN', None), 'twilio_from': getattr(settings, 'TWILIO_FROM', None)})
        self.push_adapter = PushGatewayAdapter({})

    async def create_in_app(self, user_id: Optional[str], customer_id: Optional[str], type: str, payload: str) -> Notification:
        n = Notification(user_id=user_id, customer_id=customer_id, type=type, payload=payload, read=False, created_at=datetime.utcnow())
        return await self.repo.create(n)

    async def send_email(self, to: str, subject: str, body: str, record_in_history: bool = True) -> Dict[str, Any]:
        # create EmailLog entry
        el = EmailLog(to=to, subject=subject, body=body, status='pending')
        self.session.add(el)
        await self.session.commit()
        await self.session.refresh(el)
        # enqueue celery task
        try:
            from app.notification_tasks import send_email_task
            send_email_task.apply_async(args=[str(el.id)])
            return {'status': 'enqueued', 'email_log_id': str(el.id)}
        except Exception:
            # fallback synchronous
            try:
                send_simple_email(to, subject, body)
                el.status = 'sent'
                self.session.add(el)
                await self.session.commit()
                return {'status': 'sent', 'email_log_id': str(el.id)}
            except Exception as e:
                el.status = 'failed'
                self.session.add(el)
                await self.session.commit()
                return {'status': 'failed', 'error': str(e), 'email_log_id': str(el.id)}

    async def send_sms(self, to: str, body: str) -> Dict[str, Any]:
        try:
            # enqueue SMS task
            from app.notification_tasks import send_sms_task
            send_sms_task.apply_async(args=[to, body])
            return {'status': 'enqueued'}
        except Exception as e:
            # try sync
            try:
                res = self.sms_adapter.send_sms(to, body)
                return {'status': 'sent', 'result': res}
            except Exception as ee:
                return {'status': 'failed', 'error': str(ee)}

    async def send_push(self, device_token: str, title: str, body: str, data: Dict[str, Any] = None) -> Dict[str, Any]:
        try:
            from app.notification_tasks import send_push_task
            send_push_task.apply_async(args=[device_token, title, body, data or {}])
            return {'status': 'enqueued'}
        except Exception as e:
            try:
                res = self.push_adapter.send_push(device_token, title, body, data=data)
                return {'status': 'sent', 'result': res}
            except Exception as ee:
                return {'status': 'failed', 'error': str(ee)}

    async def send_multi_channel(self, *, user_id: Optional[str]=None, customer_id: Optional[str]=None, channels: List[str]=None, email_to: Optional[str]=None, sms_to: Optional[str]=None, push_token: Optional[str]=None, title: Optional[str]=None, body: Optional[str]=None) -> Dict[str, Any]:
        channels = channels or ['in_app']
        results = {}
        # create in-app first
        if 'in_app' in channels:
            n = await self.create_in_app(user_id, customer_id, type=title or 'notification', payload=body or '')
            results['in_app'] = {'id': str(n.id)}
        if 'email' in channels and email_to:
            res = await self.send_email(email_to, title or 'Notification', body or '')
            results['email'] = res
        if 'sms' in channels and sms_to:
            res = await self.send_sms(sms_to, body or '')
            results['sms'] = res
        if 'push' in channels and push_token:
            res = await self.send_push(push_token, title or 'Notification', body or '')
            results['push'] = res
        return results

    async def list_notifications(self, user_id: Optional[str]=None, customer_id: Optional[str]=None, unread_only: bool=False, limit: int=50, offset: int=0):
        return await self.repo.list_for_user(user_id=user_id, customer_id=customer_id, unread_only=unread_only, limit=limit, offset=offset)

    async def mark_read(self, notification_id: str):
        n = await self.repo.get_by_id(notification_id)
        if not n:
            raise ValueError('notification not found')
        return await self.repo.mark_read(n)

    async def mark_unread(self, notification_id: str):
        n = await self.repo.get_by_id(notification_id)
        if not n:
            raise ValueError('notification not found')
        return await self.repo.mark_unread(n)

    async def unread_count(self, user_id: Optional[str]=None, customer_id: Optional[str]=None) -> int:
        return await self.repo.count_unread(user_id=user_id, customer_id=customer_id)
