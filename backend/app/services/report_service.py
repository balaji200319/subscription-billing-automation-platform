from typing import List, Dict, Any, Optional
from datetime import datetime
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.csv_utils import generate_csv_bytes, generate_excel_bytes
from app.core.pdf_table import generate_table_pdf_bytes

class ReportService:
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

    async def revenue_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('day', created_at) as day, COALESCE(SUM(amount),0) as total FROM payments WHERE status = 'succeeded' AND created_at >= :start AND created_at <= :end GROUP BY day ORDER BY day ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        out = []
        for r in rows:
            day = r[0]
            total = float(r[1])
            out.append({'date': day.isoformat() if hasattr(day, 'isoformat') else str(day), 'revenue': total})
        return out

    async def growth_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('day', created_at) as day, COUNT(*) as new_customers FROM customers WHERE created_at >= :start AND created_at <= :end GROUP BY day ORDER BY day ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        return [{'date': r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0]), 'new_customers': int(r[1])} for r in rows]

    async def churn_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('day', end_date) as day, COUNT(*) as cancelled FROM subscriptions WHERE status = 'cancelled' AND end_date >= :start AND end_date <= :end GROUP BY day ORDER BY day ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        return [{'date': r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0]), 'cancelled': int(r[1])} for r in rows]

    async def failed_payments_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('day', created_at) as day, COUNT(*) as failed FROM payments WHERE status = 'failed' AND created_at >= :start AND created_at <= :end GROUP BY day ORDER BY day ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        return [{'date': r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0]), 'failed_payments': int(r[1])} for r in rows]

    async def refunds_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('day', created_at) as day, COALESCE(SUM(amount),0) as refunded FROM payments WHERE status = 'refunded' AND created_at >= :start AND created_at <= :end GROUP BY day ORDER BY day ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        return [{'date': r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0]), 'refunded': float(r[1])} for r in rows]

    async def taxes_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        # sum tax from invoices
        start_dt, end_dt = self._parse_range(start, end)
        q = text("SELECT date_trunc('day', issued_at) as day, COALESCE(SUM(tax),0) as tax_total FROM invoices WHERE issued_at >= :start AND issued_at <= :end GROUP BY day ORDER BY day ASC")
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        return [{'date': r[0].isoformat() if hasattr(r[0], 'isoformat') else str(r[0]), 'tax': float(r[1])} for r in rows]

    async def plan_performance_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        # metrics per plan: active_subscriptions, new_subscriptions, revenue
        start_dt, end_dt = self._parse_range(start, end)
        q = text("""
            SELECT p.id as plan_id, p.name as plan_name,
                SUM(CASE WHEN s.status = 'active' THEN 1 ELSE 0 END) as active_subs,
                SUM(CASE WHEN s.start_date >= :start AND s.start_date <= :end THEN 1 ELSE 0 END) as new_subs,
                COALESCE(SUM(CASE WHEN inv.issued_at >= :start AND inv.issued_at <= :end THEN inv.total ELSE 0 END),0) as revenue
            FROM plans p
            LEFT JOIN subscriptions s ON s.plan_id = p.id
            LEFT JOIN invoices inv ON inv.subscription_id = s.id
            GROUP BY p.id, p.name
            ORDER BY revenue DESC
        """)
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        out = []
        for r in rows:
            out.append({'plan_id': str(r[0]), 'plan_name': r[1], 'active_subscriptions': int(r[2] or 0), 'new_subscriptions': int(r[3] or 0), 'revenue': float(r[4] or 0)})
        return out

    async def coupon_usage_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("""
            SELECT c.id as coupon_id, c.code as coupon_code,
                COUNT(r.id) as redemptions,
                COALESCE(SUM(r.discount_amount),0) as total_discount
            FROM coupons c
            LEFT JOIN coupon_redemptions r ON r.coupon_id = c.id
                AND r.redeemed_at >= :start AND r.redeemed_at <= :end
            GROUP BY c.id, c.code
            ORDER BY total_discount DESC, redemptions DESC
        """)
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        out = []
        for r in rows:
            out.append({
                'coupon_id': str(r[0]),
                'coupon_code': r[1],
                'redemptions': int(r[2] or 0),
                'total_discount': float(r[3] or 0),
            })
        return out

    async def usage_report(self, start: Optional[str]=None, end: Optional[str]=None) -> List[Dict[str, Any]]:
        start_dt, end_dt = self._parse_range(start, end)
        q = text("""
            SELECT metric, COUNT(*) as records, COALESCE(SUM(quantity),0) as total_quantity, COALESCE(SUM(amount),0) as total_amount
            FROM usage_records
            WHERE recorded_at >= :start AND recorded_at <= :end
            GROUP BY metric
            ORDER BY total_amount DESC
        """)
        res = await self.session.execute(q, {'start': start_dt, 'end': end_dt})
        rows = res.fetchall()
        out = []
        for r in rows:
            out.append({
                'metric': r[0],
                'records': int(r[1] or 0),
                'total_quantity': float(r[2] or 0),
                'total_amount': float(r[3] or 0),
            })
        return out

    # Export helpers
    async def export_as_csv(self, rows: List[Dict[str, Any]]) -> bytes:
        # normalize keys to strings
        if not rows:
            return b''
        # flatten and stringify values
        norm = []
        for r in rows:
            norm.append({k: ('' if v is None else str(v)) for k, v in r.items()})
        return generate_csv_bytes(norm)

    async def export_as_xlsx(self, rows: List[Dict[str, Any]]) -> bytes:
        if not rows:
            return b''
        norm = []
        for r in rows:
            norm.append({k: ('' if v is None else str(v)) for k, v in r.items()})
        return generate_excel_bytes(norm)

    async def export_as_pdf(self, title: str, rows: List[Dict[str, Any]]) -> bytes:
        if not rows:
            headers = []
        else:
            headers = list(rows[0].keys())
        return generate_table_pdf_bytes(title, headers, rows)
