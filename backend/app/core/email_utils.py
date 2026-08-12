import smtplib
from email.message import EmailMessage
from app.core.config import settings
import re


def _html_to_plain(html: str) -> str:
    # very small fallback to derive plain text from HTML for multipart emails
    if html is None:
        return ''
    text = re.sub('<[^<]+?>', '', html)
    # collapse whitespace
    text = re.sub('\s+', ' ', text).strip()
    return text


def send_simple_email(to_address: str, subject: str, body: str, html_body: str = None):
    """Sends a simple email using SMTP settings from config. If html_body is provided, sends multipart/alternative with plain-text fallback."""
    smtp_host = getattr(settings, 'SMTP_HOST', None)
    smtp_port = getattr(settings, 'SMTP_PORT', 25)
    smtp_user = getattr(settings, 'SMTP_USER', None)
    smtp_password = getattr(settings, 'SMTP_PASSWORD', None)
    smtp_from = getattr(settings, 'SMTP_FROM', 'noreply@example.com')
    smtp_use_tls = getattr(settings, 'SMTP_USE_TLS', True)

    if not smtp_host:
        raise RuntimeError('SMTP_HOST not configured')

    msg = EmailMessage()
    msg['Subject'] = subject
    msg['From'] = smtp_from
    msg['To'] = to_address

    if html_body:
        # multipart: set plain and html alternatives
        plain = _html_to_plain(html_body) or (body or '')
        msg.set_content(plain)
        msg.add_alternative(html_body, subtype='html')
    else:
        msg.set_content(body or '')

    with smtplib.SMTP(smtp_host, int(smtp_port)) as s:
        if smtp_user and smtp_password:
            if smtp_use_tls:
                s.starttls()
            s.login(smtp_user, smtp_password)
        s.send_message(msg)
