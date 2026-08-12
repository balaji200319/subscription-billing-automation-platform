from jinja2 import Environment, DictLoader, select_autoescape
from typing import Dict, Any, Optional
from app.core.config import settings
from app.repositories.notification_repository import NotificationRepository
from app.models import EmailLog
from sqlalchemy.ext.asyncio import AsyncSession
from app.celery_app import celery_app
from app.notification_tasks import send_email_task
from datetime import datetime

# In-memory templates so filesystem directories are not required in this environment.
TEMPLATES = {
    'welcome.html': """
    <!doctype html>
    <html>
      <head><meta charset=\"utf-8\"/></head>
      <body>
        <h1>Welcome{{ ' ' + customer_name if customer_name else '' }}!</h1>
        <p>Thanks for joining {{ company_name or 'Our Company' }}.</p>
        <p>Get started by logging into your account: <a href="{{ login_url }}">Login</a></p>
        <p>Regards,<br/>{{ company_name or 'The Team' }}</p>
      </body>
    </html>
    """,
    'verification.html': """
    <!doctype html>
    <html>
      <head><meta charset=\"utf-8\"/></head>
      <body>
        <h1>Email Verification</h1>
        <p>Hi {{ customer_name }},</p>
        <p>Please verify your email by clicking the link below:</p>
        <p><a href="{{ verification_url }}">Verify Email</a></p>
      </body>
    </html>
    """,
    'password_reset.html': """
    <!doctype html>
    <html>
      <head><meta charset=\"utf-8\"/></head>
      <body>
        <h1>Password Reset</h1>
        <p>Hi {{ customer_name }},</p>
        <p>Click the link to reset your password: <a href="{{ reset_url }}">Reset Password</a></p>
      </body>
    </html>
    """,
    'subscription_created.html': """
    <!doctype html>
    <html>
      <body>
        <h1>Subscription Created</h1>
        <p>Hi {{ customer_name }},</p>
        <p>Your subscription to {{ plan_name }} has been created. Next billing date: {{ next_billing_date }}.</p>
      </body>
    </html>
    """,
    'trial_reminder.html': """
    <!doctype html>
    <html>
      <body>
        <h1>Trial Reminder</h1>
        <p>Hi {{ customer_name }},</p>
        <p>Your trial will expire on {{ trial_end }}. Consider upgrading to continue uninterrupted service.</p>
      </body>
    </html>
    """,
    'renewal_reminder.html': """
    <!doctype html>
    <html>
      <body>
        <h1>Renewal Reminder</h1>
        <p>Hi {{ customer_name }},</p>
        <p>Your subscription of {{ plan_name }} will renew on {{ renewal_date }}.</p>
      </body>
    </html>
    """,
    'expiry_reminder.html': """
    <!doctype html>
    <html>
      <body>
        <h1>Subscription Expiring</h1>
        <p>Hi {{ customer_name }},</p>
        <p>Your subscription is expiring on {{ expiry_date }}. Please renew to keep access.</p>
      </body>
    </html>
    """,
    'payment_success.html': """
    <!doctype html>
    <html>
      <body>
        <h1>Payment Successful</h1>
        <p>Hi {{ customer_name }},</p>
        <p>We received your payment of {{ amount }} for {{ description }}. Thank you!</p>
      </body>
    </html>
    """,
    'payment_failed.html': """
    <!doctype html>
    <html>
      <body>
        <h1>Payment Failed</h1>
        <p>Hi {{ customer_name }},</p>
        <p>Your recent payment failed for {{ description }}. Please update your payment method.</p>
      </body>
    </html>
    """,
    'invoice_generated.html': """
    <!doctype html>
    <html>
      <body>
        <h1>Invoice Generated</h1>
        <p>Hi {{ customer_name }},</p>
        <p>Your invoice {{ invoice_number }} has been generated. Total: {{ total }}.</p>
        <p>Download: <a href="{{ invoice_url }}">Download Invoice</a></p>
      </body>
    </html>
    """,
    'refund_confirmation.html': """
    <!doctype html>
    <html>
      <body>
        <h1>Refund Confirmation</h1>
        <p>Hi {{ customer_name }},</p>
        <p>A refund of {{ amount }} has been issued for invoice {{ invoice_number }}. It may take a few days to reflect.</p>
      </body>
    </html>
    """,
}

class EmailTemplateService:
    def __init__(self, session: AsyncSession):
        self.session = session
        loader = DictLoader(TEMPLATES)
        self.env = Environment(loader=loader, autoescape=select_autoescape(['html', 'xml']))

    def _render(self, template_name: str, context: Dict[str, Any]) -> str:
        tmpl = self.env.get_template(template_name)
        return tmpl.render(**context)

    async def _enqueue_email_log(self, to: str, subject: str, html: str) -> str:
        # create EmailLog and enqueue celery task
        el = EmailLog(to=to, subject=subject, body=html, status='pending')
        self.session.add(el)
        await self.session.commit()
        await self.session.refresh(el)
        try:
            send_email_task.apply_async(args=[str(el.id)])
        except Exception:
            # if Celery not available, let notification_tasks fallback handle
            pass
        return str(el.id)

    async def send_welcome(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('welcome.html', context)
        subject = context.get('subject') or 'Welcome'
        return await self._enqueue_email_log(to, subject, html)

    async def send_verification(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('verification.html', context)
        subject = context.get('subject') or 'Email Verification'
        return await self._enqueue_email_log(to, subject, html)

    async def send_password_reset(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('password_reset.html', context)
        subject = context.get('subject') or 'Password Reset'
        return await self._enqueue_email_log(to, subject, html)

    async def send_subscription_created(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('subscription_created.html', context)
        subject = context.get('subject') or 'Subscription Created'
        return await self._enqueue_email_log(to, subject, html)

    async def send_trial_reminder(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('trial_reminder.html', context)
        subject = context.get('subject') or 'Trial Reminder'
        return await self._enqueue_email_log(to, subject, html)

    async def send_renewal_reminder(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('renewal_reminder.html', context)
        subject = context.get('subject') or 'Renewal Reminder'
        return await self._enqueue_email_log(to, subject, html)

    async def send_expiry_reminder(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('expiry_reminder.html', context)
        subject = context.get('subject') or 'Subscription Expiring'
        return await self._enqueue_email_log(to, subject, html)

    async def send_payment_success(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('payment_success.html', context)
        subject = context.get('subject') or 'Payment Successful'
        return await self._enqueue_email_log(to, subject, html)

    async def send_payment_failed(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('payment_failed.html', context)
        subject = context.get('subject') or 'Payment Failed'
        return await self._enqueue_email_log(to, subject, html)

    async def send_invoice_generated(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('invoice_generated.html', context)
        subject = context.get('subject') or 'Invoice Generated'
        return await self._enqueue_email_log(to, subject, html)

    async def send_refund_confirmation(self, to: str, context: Dict[str, Any]) -> str:
        html = self._render('refund_confirmation.html', context)
        subject = context.get('subject') or 'Refund Confirmation'
        return await self._enqueue_email_log(to, subject, html)
