from fastapi import APIRouter, Depends, HTTPException, Query, Response
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from typing import Optional
from app.core.deps import require_admin, get_current_user
from app.services.report_service import ReportService

router = APIRouter(prefix='/api/v1/reports', tags=['reports'])

async def get_db():
    async with async_session() as session:
        yield session

@router.get('/revenue')
async def revenue(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.revenue_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="revenue.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="revenue.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Revenue Report', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="revenue.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/growth')
async def growth(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.growth_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="growth.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="growth.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Growth Report', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="growth.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/churn')
async def churn(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.churn_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="churn.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="churn.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Churn Report', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="churn.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/failed-payments')
async def failed_payments(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.failed_payments_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="failed_payments.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="failed_payments.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Failed Payments', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="failed_payments.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/refunds')
async def refunds(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.refunds_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="refunds.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="refunds.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Refunds Report', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="refunds.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/taxes')
async def taxes(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.taxes_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="taxes.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="taxes.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Taxes Report', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="taxes.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/plan-performance')
async def plan_performance(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.plan_performance_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="plan_performance.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="plan_performance.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Plan Performance', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="plan_performance.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/coupons')
async def coupons(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.coupon_usage_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="coupon_report.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="coupon_report.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Coupon Usage Report', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="coupon_report.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')

@router.get('/usage')
async def usage_report(start: Optional[str] = Query(None), end: Optional[str] = Query(None), export: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = ReportService(session)
    rows = await svc.usage_report(start=start, end=end)
    if not export:
        return rows
    fmt = export.lower()
    if fmt == 'csv':
        b = await svc.export_as_csv(rows)
        return Response(content=b, media_type='text/csv', headers={'Content-Disposition': 'attachment; filename="usage_report.csv"'})
    if fmt in ('xlsx', 'excel'):
        b = await svc.export_as_xlsx(rows)
        return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={'Content-Disposition': 'attachment; filename="usage_report.xlsx"'})
    if fmt == 'pdf':
        b = await svc.export_as_pdf('Usage Report', rows)
        return Response(content=b, media_type='application/pdf', headers={'Content-Disposition': 'attachment; filename="usage_report.pdf"'})
    raise HTTPException(status_code=400, detail='unsupported export format')
