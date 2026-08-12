from typing import List, Dict, Optional
from datetime import datetime
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

class AnalyticsService:
    def __init__(self, session: AsyncSession):
        self.session = session

    def _parse_range(self, start: Optional[str], end: Optional[str]):
        now = datetime.utcnow()
        try:
            end_dt = datetime.fromisoformat(end) if end else now
        except Exception:
            end_dt = now
        try:
            start_dt = datetime.fromisoformat(start) if start else (end_dt.replace(hour=0, minute=0, second=0, microsecond=0))
        except Exception:
            start_dt = end_dt
        return start_dt, end_dt

    async def mrr_timeseries(self, start: Optional[str]=None, end: Optional[str]=None, group_by: str='monthly') -> List[Dict[str, any]]:
        start_dt, end_dt = self._parse_range(start, end)
        if group_by == 'daily':
            trunc = "day"
        elif group_by == 'weekly':
            trunc = 'week'
        else:
            trunc = 'month'
        q = text(f"SELECT date_trunc('{trunc}', issued_at) as period, COALESCE(SUM(total),0) as mrr FROM invoices WHERE status = 'paid' AND issued_at >= :start AND issued_at <= :end GROUP BY period ORDER BY period ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        out = [{'period': (r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0])), 'mrr': float(r[1])} for r in rows]
        return out

    async def arr(self, start: Optional[str]=None, end: Optional[str]=None) -> Dict[str, float]:
        start_dt, end_dt = self._parse_range(start, end)
        # ARR approximate by summing annualized invoice totals in range
        q = text("SELECT COALESCE(SUM(total),0) FROM invoices WHERE status = 'paid' AND issued_at >= :start AND issued_at <= :end")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        total = float(res.scalar() or 0)
        # simple approximation: ARR = total in period * (12 / months)
        months = max(1, ((end_dt - start_dt).days / 30.0))
        arr = total * (12.0 / months)
        return {'arr': arr}

    async def failed_payments(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('day', created_at) as day, COUNT(*) as failed FROM payments WHERE status = 'failed' AND created_at >= :start AND created_at <= :end GROUP BY day ORDER BY day ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        return [{'date': (r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0])), 'failed': int(r[1])} for r in rows]

    async def churn_rate(self, start: Optional[str]=None, end: Optional[str]=None) -> Dict[str, float]:
        start_dt, end_dt = self._parse_range(start, end)
        q_cancelled = text("SELECT COUNT(*) FROM subscriptions WHERE status = 'cancelled' AND end_date >= :start AND end_date <= :end")
        res = await self.session.execute(q_cancelled, {'start': start_dt, 'end': end_dt})
        cancelled = int(res.scalar() or 0)
        q_active_at_start = text("SELECT COUNT(*) FROM subscriptions WHERE start_date < :start AND (end_date IS NULL OR end_date >= :start)")
        res = await self.session.execute(q_active_at_start, {'start': start_dt})
        active_at_start = int(res.scalar() or 0)
        churn_rate = (cancelled / active_at_start) if active_at_start > 0 else 0.0
        return {'churn_rate': churn_rate, 'cancelled': cancelled, 'active_at_start': active_at_start}

    async def subscription_growth(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('month', start_date) as month, COUNT(*) as new_subscriptions FROM subscriptions WHERE start_date >= :start AND start_date <= :end GROUP BY month ORDER BY month ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        return [{'month': (r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0])), 'new_subscriptions': int(r[1])} for r in rows]

    # Placeholder/coarse implementations for LTV/ARPU/NRR/GRR/cohorts — to be implemented with more detailed logic later
    async def ltv(self, customer_id: Optional[str]=None, months: int=12) -> Dict[str, float]:
        # naive LTV: average monthly revenue per customer * months
        q = text("SELECT COALESCE(AVG(total),0) FROM invoices WHERE status = 'paid'")
        res = await self.session.execute(q)
        avg = float(res.scalar() or 0)
        return {'ltv_estimate': avg * months}

    async def arpu(self, start: Optional[str]=None, end: Optional[str]=None) -> Dict[str, float]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT COALESCE(SUM(total),0) as revenue, COUNT(DISTINCT customer_id) as customers FROM invoices WHERE status = 'paid' AND issued_at >= :start AND issued_at <= :end")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        r = res.fetchone()
        revenue = float(r[0] or 0)
        customers = int(r[1] or 0)
        arpu = (revenue / customers) if customers > 0 else 0.0
        return {'arpu': arpu, 'revenue': revenue, 'customers': customers}

    async def refunds(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('day', created_at) as day, COALESCE(SUM(amount),0) as refunded FROM payments WHERE status = 'refunded' AND created_at >= :start AND created_at <= :end GROUP BY day ORDER BY day ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        return [{'date': (r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0])), 'refunded': float(r[1])} for r in rows]
