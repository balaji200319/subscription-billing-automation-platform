from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.db.session import async_session
from datetime import datetime, timedelta
from typing import Optional, List
from app.core.deps import require_admin, get_current_user

router = APIRouter(prefix='/api/v1/admin', tags=['admin'])

async def get_db():
    async with async_session() as session:
        yield session

def _parse_time_range(start: Optional[str], end: Optional[str]):
    now = datetime.utcnow()
    try:
        end_dt = datetime.fromisoformat(end) if end else now
    except Exception:
        end_dt = now
    try:
        start_dt = datetime.fromisoformat(start) if start else (end_dt - timedelta(days=30))
    except Exception:
        start_dt = end_dt - timedelta(days=30)
    return start_dt, end_dt

@router.get('/overview')
async def overview(start: Optional[str] = Query(None), end: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    """Return key metrics for admin dashboard over an optional time range (ISO datetimes)."""
    start_dt, end_dt = _parse_time_range(start, end)

    # Active customers
    q_active_customers = text("SELECT COUNT(*) FROM customers WHERE archived = false AND status = 'active'")
    res = await session.execute(q_active_customers)
    active_customers = int(res.scalar() or 0)

    # Active subscriptions
    q_active_subs = text("SELECT COUNT(*) FROM subscriptions WHERE status = 'active'")
    res = await session.execute(q_active_subs)
    active_subs = int(res.scalar() or 0)

    # New customers in range
    q_new_customers = text("SELECT COUNT(*) FROM customers WHERE created_at >= :start AND created_at <= :end")
    res = await session.execute(q_new_customers, {'start': start_dt, 'end': end_dt})
    new_customers = int(res.scalar() or 0)

    # Revenue (sum of payments succeeded in range)
    q_revenue = text("SELECT COALESCE(SUM(amount),0) FROM payments WHERE status = 'succeeded' AND created_at >= :start AND created_at <= :end")
    res = await session.execute(q_revenue, {'start': start_dt, 'end': end_dt})
    revenue = float(res.scalar() or 0)

    # Payments failed
    q_failed = text("SELECT COUNT(*) FROM payments WHERE status = 'failed' AND created_at >= :start AND created_at <= :end")
    res = await session.execute(q_failed, {'start': start_dt, 'end': end_dt})
    failed_payments = int(res.scalar() or 0)

    # Usage totals
    q_usage = text("SELECT COALESCE(SUM(amount),0) FROM usage_records WHERE recorded_at >= :start AND recorded_at <= :end")
    res = await session.execute(q_usage, {'start': start_dt, 'end': end_dt})
    usage_revenue = float(res.scalar() or 0)

    # MRR: normalize plan prices to monthly for active subscriptions
    q_mrr = text("""
        SELECT COALESCE(SUM(
            CASE p.billing_cycle
                WHEN 'monthly' THEN p.price
                WHEN 'yearly' THEN p.price/12.0
                WHEN 'weekly' THEN p.price * 52.0 / 12.0
                WHEN 'daily' THEN p.price * 365.0 / 12.0
                WHEN 'quarterly' THEN p.price * 4.0 / 12.0
                ELSE p.price
            END
        ),0) FROM subscriptions s JOIN plans p ON s.plan_id = p.id WHERE s.status = 'active'
    """)
    res = await session.execute(q_mrr)
    mrr = float(res.scalar() or 0)
    arr = mrr * 12.0

    # Churn rate: cancellations in range / active at start
    q_cancelled = text("SELECT COUNT(*) FROM subscriptions WHERE status = 'cancelled' AND end_date >= :start AND end_date <= :end")
    res = await session.execute(q_cancelled, {'start': start_dt, 'end': end_dt})
    cancelled = int(res.scalar() or 0)

    q_active_at_start = text("SELECT COUNT(*) FROM subscriptions WHERE start_date < :start AND (end_date IS NULL OR end_date >= :start)")
    res = await session.execute(q_active_at_start, {'start': start_dt})
    active_at_start = int(res.scalar() or 0)
    churn_rate = (cancelled / active_at_start) if active_at_start > 0 else 0.0

    # Growth rate: new customers / customers at start
    q_customers_start = text("SELECT COUNT(*) FROM customers WHERE created_at < :start")
    res = await session.execute(q_customers_start, {'start': start_dt})
    customers_at_start = int(res.scalar() or 0)
    growth_rate = (new_customers / customers_at_start) if customers_at_start > 0 else 0.0

    return {
        'start': start_dt.isoformat(),
        'end': end_dt.isoformat(),
        'active_customers': active_customers,
        'active_subscriptions': active_subs,
        'new_customers': new_customers,
        'revenue': revenue,
        'usage_revenue': usage_revenue,
        'failed_payments': failed_payments,
        'mrr': mrr,
        'arr': arr,
        'cancelled_subscriptions': cancelled,
        'churn_rate': churn_rate,
        'growth_rate': growth_rate,
    }

@router.get('/revenue-timeseries')
async def revenue_timeseries(start: Optional[str] = Query(None), end: Optional[str] = Query(None), group_by: Optional[str] = Query('daily'), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    """Return a time series of revenue (payments succeeded) grouped by day/week/month between start and end."""
    start_dt, end_dt = _parse_time_range(start, end)
    # choose date trunc depending on group_by
    if group_by == 'daily':
        date_trunc = 'day'
    elif group_by == 'weekly':
        date_trunc = 'week'
    elif group_by == 'monthly':
        date_trunc = 'month'
    else:
        date_trunc = 'day'

    q = text(f"SELECT date_trunc('{date_trunc}', created_at) as period, COALESCE(SUM(amount),0) as total FROM payments WHERE status = 'succeeded' AND created_at >= :start AND created_at <= :end GROUP BY period ORDER BY period ASC")
    res = await session.execute(q, {'start': start_dt, 'end': end_dt})
    rows = res.fetchall()
    out = []
    for r in rows:
        period = r[0]
        total = float(r[1])
        out.append({'period': period.isoformat() if hasattr(period, 'isoformat') else str(period), 'total': total})
    return out

@router.get('/payments')
async def payment_metrics(start: Optional[str] = Query(None), end: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    start_dt, end_dt = _parse_time_range(start, end)
    q = text("SELECT status, COUNT(*) FROM payments WHERE created_at >= :start AND created_at <= :end GROUP BY status")
    res = await session.execute(q, {'start': start_dt, 'end': end_dt})
    rows = res.fetchall()
    out = {row[0]: int(row[1]) for row in rows}
    return out
