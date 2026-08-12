from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Response, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, desc
import os
from app.db.session import async_session
from app.services.customer_service import CustomerService
from app.schemas.customer import (
    CustomerCreate,
    CustomerOut,
    CustomerUpdate,
    TagOut,
    NoteOut,
    DocumentOut,
)
from app.models import ActivityTimeline
from typing import Optional

from app.core.deps import get_current_user, require_admin

router = APIRouter(prefix="/api/v1/customers", tags=["customers"]) 

async def get_db():
    async with async_session() as session:
        yield session

@router.post('', response_model=CustomerOut)
async def create_customer(payload: CustomerCreate, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    try:
        cust = await svc.create_customer(payload, actor_id=str(current_user.id))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    return CustomerOut.from_orm(cust)

@router.get('', response_model=dict)
async def list_customers(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    search: Optional[str] = Query(None),
    country: Optional[str] = Query(None),
    tag: Optional[str] = Query(None),
    archived: Optional[bool] = Query(None),
    status: Optional[str] = Query(None),
    tax_id: Optional[str] = Query(None),
    sort_by: str = Query('created_at'),
    sort_order: str = Query('desc'),
    session: AsyncSession = Depends(get_db),
    current_user = Depends(get_current_user),
):
    svc = CustomerService(session)
    items, total = await svc.list_customers(page=page, size=size, search=search, country=country, tag=tag, archived=archived, status=status, tax_id=tax_id, sort_by=sort_by, sort_order=sort_order)
    return {"items": [CustomerOut.from_orm(item) for item in items], "total": total, "page": page, "size": size}

# export CSV / Excel
@router.get('/export.csv')
async def export_csv(search: Optional[str] = Query(None), country: Optional[str] = Query(None), tag: Optional[str] = Query(None), archived: Optional[bool] = Query(None), status: Optional[str] = Query(None), tax_id: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CustomerService(session)
    filters = {"search": search, "country": country, "tag": tag, "archived": archived, "status": status, "tax_id": tax_id}

    # stream CSV in pages to avoid large memory use
    import csv
    import io

    async def row_generator():
        header = ['id','name','email','phone','country','billing_address','shipping_address','tax_id']
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(header)
        yield buf.getvalue().encode()
        buf.seek(0)
        buf.truncate(0)

        page = 1
        page_size = 1000
        while True:
            items, total = await svc.list_customers(page=page, size=page_size, search=filters.get('search'), country=filters.get('country'), tag=filters.get('tag'), archived=filters.get('archived'), status=filters.get('status'), tax_id=filters.get('tax_id'))
            if not items:
                break
            for c in items:
                writer.writerow([str(c.id), c.name or '', c.email or '', c.phone or '', c.country or '', c.billing_address or '', c.shipping_address or '', c.tax_id or ''])
                yield buf.getvalue().encode()
                buf.seek(0)
                buf.truncate(0)
            page += 1

    # audit
    await svc.repo.add_audit_log(str(current_user.id), action='export_customers_csv_stream', resource='customers', detail=f"filters:{filters}")

    return StreamingResponse(row_generator(), media_type='text/csv', headers={"Content-Disposition": "attachment; filename=customers.csv"})

@router.get('/export.xlsx')
async def export_xlsx(search: Optional[str] = Query(None), country: Optional[str] = Query(None), tag: Optional[str] = Query(None), archived: Optional[bool] = Query(None), status: Optional[str] = Query(None), tax_id: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CustomerService(session)
    filters = {"search": search, "country": country, "tag": tag, "archived": archived, "status": status, "tax_id": tax_id}
    # small in-memory export (keeps compatibility)
    data = await svc.export_excel(filters, actor_id=str(current_user.id))
    return Response(content=data, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', headers={"Content-Disposition": "attachment; filename=customers.xlsx"})


@router.post('/export-xlsx/start')
async def start_export_xlsx(background_tasks: BackgroundTasks, search: Optional[str] = Query(None), country: Optional[str] = Query(None), tag: Optional[str] = Query(None), archived: Optional[bool] = Query(None), status: Optional[str] = Query(None), tax_id: Optional[str] = Query(None), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CustomerService(session)
    filters = {"search": search, "country": country, "tag": tag, "archived": archived, "status": status, "tax_id": tax_id}
    import time, os
    timestamp = int(time.time())
    filename = f"customers_{timestamp}.xlsx"
    storage_root = 'uploads'
    exports_dir = os.path.join(storage_root, 'exports')
    os.makedirs(exports_dir, exist_ok=True)
    dest = os.path.join(exports_dir, filename)

    # schedule via Celery if available
    try:
        from app.export_tasks import export_customers_xlsx_task
        # enqueue Celery task
        async_filters = dict(filters)
        res = export_customers_xlsx_task.apply_async(args=[async_filters, str(current_user.id)])
        task_id = res.id
        status_url = f"/api/v1/customers/export-xlsx/status/{task_id}"
        return {"status": "started", "task_id": task_id, "status_url": status_url}
    except Exception:
        # fallback to background task if Celery not available
        background_tasks.add_task(svc.export_excel_to_file, filters, dest, str(current_user.id))
        download_url = f"/uploads/exports/{filename}"
        return {"status": "started", "download_url": download_url, "filename": filename}

@router.get('/{customer_id}', response_model=CustomerOut)
async def get_customer(customer_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    c = await svc.get_customer(customer_id)
    if not c:
        raise HTTPException(status_code=404, detail='Customer not found')
    return CustomerOut.from_orm(c)

@router.put('/{customer_id}', response_model=CustomerOut)
async def update_customer(customer_id: str, payload: CustomerUpdate, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    try:
        updated = await svc.update_customer(customer_id, payload, actor_id=str(current_user.id))
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    if not updated:
        raise HTTPException(status_code=404, detail='Customer not found')
    return CustomerOut.from_orm(updated)

@router.delete('/{customer_id}')
async def delete_customer(customer_id: str, force: Optional[bool] = Query(False), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CustomerService(session)
    ok = await svc.delete_customer(customer_id, force=force, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Customer not found')
    return {"msg": "deleted"}

@router.post('/{customer_id}/archive')
async def archive_customer(customer_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CustomerService(session)
    ok = await svc.archive_customer(customer_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Customer not found')
    return {"msg": "archived"}

@router.post('/{customer_id}/restore')
async def restore_customer(customer_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CustomerService(session)
    ok = await svc.restore_customer(customer_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Customer not found')
    return {"msg": "restored"}

# tags
@router.post('/{customer_id}/tags', response_model=TagOut)
async def add_tag(customer_id: str, payload: dict, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    name = payload.get('name')
    if not name:
        raise HTTPException(status_code=400, detail='name required')
    svc = CustomerService(session)
    t = await svc.add_tag(customer_id, name, actor_id=str(current_user.id))
    if not t:
        raise HTTPException(status_code=404, detail='Customer not found')
    return t

@router.delete('/{customer_id}/tags/{tag_id}')
async def remove_tag(customer_id: str, tag_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    ok = await svc.remove_tag(customer_id, tag_id, actor_id=str(current_user.id))
    if not ok:
        raise HTTPException(status_code=404, detail='Not found')
    return {"msg": "removed"}

# notes
@router.post('/{customer_id}/notes', response_model=NoteOut)
async def add_note(customer_id: str, payload: dict, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    body = payload.get('body')
    author_id = payload.get('author_id') or str(current_user.id)
    if not body:
        raise HTTPException(status_code=400, detail='body required')
    svc = CustomerService(session)
    note = await svc.add_note(customer_id, body, author_id)
    if not note:
        raise HTTPException(status_code=404, detail='Customer not found')
    return note

@router.get('/{customer_id}/notes', response_model=list[NoteOut])
async def list_notes(customer_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    notes = await svc.list_notes(customer_id)
    return notes

# documents
@router.post('/{customer_id}/documents', response_model=DocumentOut)
async def upload_document(customer_id: str, file: UploadFile = File(...), session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    doc = await svc.upload_document(customer_id, file, uploaded_by=str(current_user.id))
    if not doc:
        raise HTTPException(status_code=404, detail='Customer not found')
    return doc

@router.get('/{customer_id}/documents', response_model=list[DocumentOut])
async def list_documents(customer_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    docs = await svc.list_documents(customer_id)
    return docs

@router.get('/{customer_id}/documents/{doc_id}')
async def download_document(customer_id: str, doc_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    docs = await svc.list_documents(customer_id)
    doc = next((d for d in docs if str(d.id) == str(doc_id)), None)
    if not doc:
        raise HTTPException(status_code=404, detail='Document not found')
    # serve file from uploads
    from fastapi.responses import FileResponse
    storage_root = 'uploads'
    abs_path = os.path.join(storage_root, doc.path)
    if not os.path.exists(abs_path):
        raise HTTPException(status_code=404, detail='File not found on disk')
    return FileResponse(abs_path, media_type=doc.mimetype or 'application/octet-stream', filename=doc.filename)

# timeline
@router.get('/{customer_id}/timeline')
async def get_timeline(customer_id: str, session: AsyncSession = Depends(get_db), current_user = Depends(get_current_user)):
    svc = CustomerService(session)
    # simple access via repository
    customer = await svc.get_customer(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail='Customer not found')
    timeline = await svc.repo.session.execute(select(ActivityTimeline).where(ActivityTimeline.customer_id == customer.id).order_by(desc(ActivityTimeline.created_at)))
    entries = timeline.scalars().all()
    return entries

# bulk import
@router.post('/bulk-import')
async def bulk_import(file: UploadFile = File(...), session: AsyncSession = Depends(get_db), current_user = Depends(require_admin)):
    svc = CustomerService(session)
    content = await file.read()
    res = await svc.bulk_import_csv(content, actor_id=str(current_user.id))
    return res
