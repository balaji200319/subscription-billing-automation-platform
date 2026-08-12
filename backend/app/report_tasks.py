from app.celery_app import celery_app
import asyncio
from app.db.session import async_session
from datetime import datetime, timedelta
import csv
import os

@celery_app.task(name='generate_daily_reports')
def generate_daily_reports():
    async def _run():
        async with async_session() as session:
            # very simple daily revenue report: sum of paid payments for yesterday
            yesterday = datetime.utcnow().date() - timedelta(days=1)
            start = datetime(yesterday.year, yesterday.month, yesterday.day)
            end = start + timedelta(days=1)
            try:
                q = await session.execute("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status = 'succeeded' AND created_at >= :start AND created_at < :end", {'start': start, 'end': end})
                total = q.scalar()
            except Exception:
                total = 0
            # write CSV
            out_dir = os.path.join('uploads', 'reports')
            os.makedirs(out_dir, exist_ok=True)
            filename = f"daily-report-{start.strftime('%Y%m%d')}.csv"
            path = os.path.join(out_dir, filename)
            with open(path, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(['date','total_revenue'])
                writer.writerow([start.isoformat(), float(total or 0)])
            return {'file': path, 'total': float(total or 0)}
    try:
        return asyncio.run(_run())
    except Exception as e:
        return {'status': 'error', 'msg': str(e)}

@celery_app.task(name='generate_weekly_reports')
def generate_weekly_reports():
    # placeholder: could aggregate weekly
    return generate_daily_reports()

@celery_app.task(name='generate_monthly_reports')
def generate_monthly_reports():
    # placeholder
    return generate_daily_reports()
