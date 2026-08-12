from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.services.plan_service import PlanService
from app.schemas.plan import PlanCreate, PlanOut, PlanUpdate, PlanClone, PlanVersionOut
from app.services.report_service import ReportService
from app.core.csv_utils import parse_csv_bytes
from typing import Optional, List, Dict, Any
import json

router = APIRouter(prefix="/api/v1/plans", tags=["plans"]) 

async def get_db():
    async with async_session() as session:
        yield session

@router.post('', response_model=PlanOut)
async def create_plan(payload: PlanCreate, session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    existing = await svc.repo.get_by_slug(payload.slug)
    if existing:
        raise HTTPException(status_code=400, detail='Slug already in use')
    plan = await svc.create_plan(payload)
    return plan

@router.get('', response_model=dict)
async def list_plans(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    active: Optional[bool] = Query(None),
    archived: Optional[bool] = Query(None),
    visibility: Optional[str] = Query(None),
    billing_cycle: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    sort: Optional[str] = Query(None),
    sort_by: str = Query('created_at'),
    sort_order: str = Query('desc'),
    session: AsyncSession = Depends(get_db),
):
    if sort:
        parts = sort.split(':')
        sort_by = parts[0] or sort_by
        if len(parts) > 1:
            sort_order = parts[1] if parts[1] in ('asc', 'desc') else sort_order
    svc = PlanService(session)
    items, total = await svc.list_plans(
        page=page,
        size=size,
        search=search,
        active=active,
        archived=archived,
        visibility=visibility,
        billing_cycle=billing_cycle,
        min_price=min_price,
        max_price=max_price,
        sort_by=sort_by,
        sort_order=sort_order,
    )
    return {"items": items, "total": total, "page": page, "size": size}

@router.get('/{plan_id}', response_model=PlanOut)
async def get_plan(plan_id: str, session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    p = await svc.get_plan(plan_id)
    if not p:
        raise HTTPException(status_code=404, detail='Plan not found')
    return p

@router.put('/{plan_id}', response_model=PlanOut)
async def update_plan(plan_id: str, payload: PlanUpdate, session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    try:
        updated = await svc.update_plan(plan_id, payload)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not updated:
        raise HTTPException(status_code=404, detail='Plan not found')
    return updated

@router.delete('/{plan_id}')
async def delete_plan(plan_id: str, session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    ok = await svc.delete_plan(plan_id)
    if not ok:
        raise HTTPException(status_code=404, detail='Plan not found')
    return {"msg": "deleted"}

@router.post('/{plan_id}/archive')
async def archive_plan(plan_id: str, session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    ok = await svc.archive_plan(plan_id)
    if not ok:
        raise HTTPException(status_code=404, detail='Plan not found')
    return {"msg": "archived"}

@router.post('/{plan_id}/restore')
async def restore_plan(plan_id: str, session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    ok = await svc.restore_plan(plan_id)
    if not ok:
        raise HTTPException(status_code=404, detail='Plan not found')
    return {"msg": "restored"}

@router.post('/{plan_id}/clone', response_model=PlanOut)
async def clone_plan(plan_id: str, payload: PlanClone, session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    cloned = await svc.clone_plan(plan_id, payload)
    if not cloned:
        raise HTTPException(status_code=404, detail='Plan not found')
    return cloned

@router.get('/{plan_id}/history', response_model=List[PlanVersionOut])
async def plan_history(plan_id: str, session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    return await svc.get_plan_history(plan_id)

@router.get('/compare', response_model=Dict[str, Any])
async def compare_plans(left: str = Query(...), right: str = Query(...), session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    result = await svc.compare_plans(left, right)
    if result is None:
        raise HTTPException(status_code=404, detail='Plan not found')
    return result

@router.post('/import')
async def import_plans(file: UploadFile = File(...), session: AsyncSession = Depends(get_db)):
    svc = PlanService(session)
    rows = parse_csv_bytes(await file.read())
    result = await svc.import_plans(rows)
    return result

@router.get('/export.csv')
async def export_plans_csv(
    search: Optional[str] = Query(None),
    active: Optional[bool] = Query(None),
    archived: Optional[bool] = Query(None),
    visibility: Optional[str] = Query(None),
    billing_cycle: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    svc = PlanService(session)
    items, _ = await svc.list_plans(
        page=1,
        size=10000,
        search=search,
        active=active,
        archived=archived,
        visibility=visibility,
        billing_cycle=billing_cycle,
        min_price=min_price,
        max_price=max_price,
    )

    def row_generator():
        header = [
            'id', 'name', 'slug', 'description', 'price', 'setup_fee', 'billing_cycle', 'trial_days',
            'active', 'archived', 'visibility', 'version', 'feature_limits', 'user_limit',
            'storage_limit', 'api_limit', 'addons', 'optional_features', 'created_at',
        ]
        import csv, io
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(header)
        yield buf.getvalue().encode()
        buf.seek(0)
        buf.truncate(0)
        for plan in items:
            writer.writerow([
                str(plan.id), plan.name or '', plan.slug or '', plan.description or '', str(plan.price), str(plan.setup_fee), plan.billing_cycle or '',
                plan.trial_days, plan.active, plan.archived, plan.visibility or '', plan.version, json.dumps(plan.feature_limits or {}),
                plan.user_limit if plan.user_limit is not None else '', plan.storage_limit if plan.storage_limit is not None else '',
                plan.api_limit if plan.api_limit is not None else '', json.dumps(plan.addons or []), json.dumps(plan.optional_features or []), plan.created_at.isoformat() if plan.created_at else '',
            ])
            yield buf.getvalue().encode()
            buf.seek(0)
            buf.truncate(0)

    return StreamingResponse(row_generator(), media_type='text/csv', headers={"Content-Disposition": "attachment; filename=plans.csv"})

@router.get('/export.xlsx')
async def export_plans_xlsx(
    search: Optional[str] = Query(None),
    active: Optional[bool] = Query(None),
    archived: Optional[bool] = Query(None),
    visibility: Optional[str] = Query(None),
    billing_cycle: Optional[str] = Query(None),
    min_price: Optional[float] = Query(None),
    max_price: Optional[float] = Query(None),
    session: AsyncSession = Depends(get_db),
):
    svc = PlanService(session)
    items, _ = await svc.list_plans(
        page=1,
        size=10000,
        search=search,
        active=active,
        archived=archived,
        visibility=visibility,
        billing_cycle=billing_cycle,
        min_price=min_price,
        max_price=max_price,
    )
    rows = []
    for plan in items:
        rows.append({
            'id': str(plan.id),
            'name': plan.name,
            'slug': plan.slug,
            'description': plan.description or '',
            'price': float(plan.price or 0),
            'setup_fee': float(plan.setup_fee or 0),
            'billing_cycle': plan.billing_cycle or '',
            'trial_days': plan.trial_days,
            'active': plan.active,
            'archived': plan.archived,
            'visibility': plan.visibility or '',
            'version': plan.version,
            'feature_limits': plan.feature_limits or {},
            'features': [
                {
                    'key': f.key,
                    'name': f.name,
                    'description': f.description,
                    'limit': f.limit,
                    'unit': f.unit,
                }
                for f in getattr(plan, 'features', [])
            ],
            'user_limit': plan.user_limit,
            'storage_limit': plan.storage_limit,
            'api_limit': plan.api_limit,
            'api_usage_price': float(plan.api_usage_price or 0),
            'storage_usage_price': float(plan.storage_usage_price or 0),
            'email_usage_price': float(plan.email_usage_price or 0),
            'sms_usage_price': float(plan.sms_usage_price or 0),
            'active_user_price': float(plan.active_user_price or 0),
            'seat_price': float(plan.seat_price or 0),
            'addons': [
                {
                    'code': a.code,
                    'name': a.name,
                    'price': float(a.price or 0),
                    'description': a.description,
                }
                for a in getattr(plan, 'addons_rel', [])
            ],
            'optional_features': plan.optional_features or [],
            'created_at': plan.created_at.isoformat() if plan.created_at else None,
        })
    rpt = ReportService(session)
    b = await rpt.export_as_xlsx(rows)
    return Response(content=b, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={"Content-Disposition": "attachment; filename=plans.xlsx"})

@router.get('/{plan_id}/audit-logs')
async def plan_audit_logs(plan_id: str, session: AsyncSession = Depends(get_db)):
    from app.models import PlanAuditLog
    from sqlalchemy import select, desc
    res = await session.execute(select(PlanAuditLog).where(PlanAuditLog.plan_id == plan_id).order_by(desc(PlanAuditLog.created_at)))
    entries = res.scalars().all()
    return [
        {
            'id': str(entry.id),
            'actor_id': str(entry.actor_id) if entry.actor_id else None,
            'action': entry.action,
            'resource': str(entry.plan_id) if entry.plan_id else None,
            'detail': entry.detail,
            'created_at': entry.created_at.isoformat() if entry.created_at else None,
        }
        for entry in entries
    ]
