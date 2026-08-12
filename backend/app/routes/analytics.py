from fastapi import APIRouter, Depends, Query, HTTPException, Response
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from app.db.session import async_session
from app.services.analytics_service import AnalyticsService
from app.services.report_service import ReportService

router = APIRouter(prefix='/api/v1/analytics', tags=['analytics'])

async def get_db():
    async with async_session() as session:
        yield session

@router.get('/mrr')
async def mrr(start: Optional[str] = Query(None), end: Optional[str] = Query(None), group_by: Optional[str] = Query('monthly'), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db)):
    svc = AnalyticsService(session)
    rows = await svc.mrr_timeseries(start=start, end=end, group_by=group_by)
    if not export:
        return rows
    fmt = export.lower()
    rpt = ReportService(session)
    if fmt == 'csv':
        b = await rpt.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="mrr.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await rpt.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="mrr.xlsx"'})
    if fmt == 'pdf':
        b = await rpt.export_as_pdf('MRR', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="mrr.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/arr')
async def arr(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db)):
    svc = AnalyticsService(session)
    row = await svc.arr(start=start, end=end)
    if not export:
        return row
    fmt = export.lower()
    rpt = ReportService(session)
    rows = [row]
    if fmt == 'csv':
        b = await rpt.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="arr.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await rpt.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="arr.xlsx"'})
    if fmt == 'pdf':
        b = await rpt.export_as_pdf('ARR', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="arr.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/failed-payments')
async def failed_payments(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db)):
    svc = AnalyticsService(session)
    rows = await svc.failed_payments(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    rpt = ReportService(session)
    if fmt == 'csv':
        b = await rpt.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="failed_payments.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await rpt.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="failed_payments.xlsx"'})
    if fmt == 'pdf':
        b = await rpt.export_as_pdf('Failed Payments', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="failed_payments.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/churn')
async def churn(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db)):
    svc = AnalyticsService(session)
    row = await svc.churn_rate(start=start, end=end)
    if not export:
        return row
    fmt = export.lower()
    rpt = ReportService(session)
    rows = [row]
    if fmt == 'csv':
        b = await rpt.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="churn.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await rpt.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="churn.xlsx"'})
    if fmt == 'pdf':
        b = await rpt.export_as_pdf('Churn', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="churn.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/subscription-growth')
async def subscription_growth(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db)):
    svc = AnalyticsService(session)
    rows = await svc.subscription_growth(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    rpt = ReportService(session)
    if fmt == 'csv':
        b = await rpt.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="subscription_growth.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await rpt.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="subscription_growth.xlsx"'})
    if fmt == 'pdf':
        b = await rpt.export_as_pdf('Subscription Growth', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="subscription_growth.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/ltv')
async def ltv(customer_id: Optional[str] = Query(None), months: Optional[int] = Query(12), session: AsyncSession = Depends(get_db)):
    svc = AnalyticsService(session)
    row = await svc.ltv(customer_id=customer_id, months=months)
    return row

@router.get('/arpu')
async def arpu(start: Optional[str] = Query(None), end: Optional[str] = Query(None), session: AsyncSession = Depends(get_db)):
    svc = AnalyticsService(session)
    row = await svc.arpu(start=start, end=end)
    return row

@router.get('/refunds')
async def refunds(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db)):
    svc = AnalyticsService(session)
    rows = await svc.refunds(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    rpt = ReportService(session)
    if fmt == 'csv':
        b = await rpt.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="refunds.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await rpt.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="refunds.xlsx"'})
    if fmt == 'pdf':
        b = await rpt.export_as_pdf('Refunds', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="refunds.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')
