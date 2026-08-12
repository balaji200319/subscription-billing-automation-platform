from celery import Celery
from app.core.config import settings

broker = getattr(settings, 'REDIS_URL', 'redis://redis:6379/0')
backend = getattr(settings, 'REDIS_URL', 'redis://redis:6379/1')

celery_app = Celery('billing_tasks', broker=broker, backend=backend)

celery_app.conf.update(
    task_serializer='json',
    accept_content=['json'],
    result_serializer='json',
    timezone='UTC',
    enable_utc=True,
    beat_schedule={
        # process payment retries hourly
        'process-payment-retries-every-hour': {
            'task': 'process_payment_retries',
            'schedule': 3600.0,
        },
        # run billing cycles once per hour (can be tuned to daily)
        'run-billing-cycle-every-hour': {
            'task': 'run_billing_cycle_task',
            'schedule': 3600.0,
        },
        # run subscription maintenance every hour
        'subscription-maintenance-every-hour': {
            'task': 'run_subscription_maintenance',
            'schedule': 3600.0,
        },
        # generate invoices and send pending once per hour
        'generate-pending-invoices-every-hour': {
            'task': 'generate_and_send_pending_invoices',
            'schedule': 3600.0,
        },
        # cleanup old exports daily
        'cleanup-old-exports-daily': {
            'task': 'cleanup_old_exports',
            'schedule': 86400.0,
        },
        # daily reports
        'generate-daily-reports': {
            'task': 'generate_daily_reports',
            'schedule': 86400.0,
        },
        'generate-weekly-reports': {
            'task': 'generate_weekly_reports',
            'schedule': 604800.0,
        },
        'generate-monthly-reports': {
            'task': 'generate_monthly_reports',
            'schedule': 2592000.0,
        },
    }
)

# Import task modules so Celery worker and beat know about all registered tasks.
from app import billing_tasks  # noqa: F401
from app import subscription_tasks  # noqa: F401
from app import payment_retry_tasks  # noqa: F401
from app import invoice_tasks  # noqa: F401
from app import export_tasks  # noqa: F401
from app import notification_tasks  # noqa: F401
from app import report_tasks  # noqa: F401
from app import cleanup_tasks  # noqa: F401
