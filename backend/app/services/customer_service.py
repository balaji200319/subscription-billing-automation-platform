from app.repositories.customer_repository import CustomerRepository
from app.schemas.customer import CustomerCreate, CustomerUpdate
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Tuple, List, Optional
from app.models import Customer
from app.core.file_utils import save_upload_file
from app.core.csv_utils import parse_csv_bytes, generate_csv_bytes, generate_excel_bytes
from fastapi import UploadFile

class CustomerService:
    ALLOWED_STATUSES = {"active", "inactive", "suspended"}

    def __init__(self, session: AsyncSession):
        self.repo = CustomerRepository(session)

    async def create_customer(self, payload: CustomerCreate, actor_id: Optional[str] = None):
        data = payload.dict()
        # validation: unique email
        existing = await self.repo.get_by_email(data['email'])
        if existing:
            raise ValueError("Email already in use")
        customer = await self.repo.create(**data)
        # audit
        await self.repo.add_audit_log(actor_id, action='create_customer', resource=str(customer.id), detail=f"Created customer {customer.email}")
        await self.repo.add_timeline_entry(customer, type='created', payload=f"Customer created by {actor_id}", actor_id=actor_id)
        return customer

    async def get_customer(self, customer_id: str):
        return await self.repo.get_by_id(customer_id)

    async def update_customer(self, customer_id: str, payload: CustomerUpdate, actor_id: Optional[str] = None):
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return None
        data = payload.dict(exclude_unset=True)
        # validate status if provided
        status = data.get('status')
        if status and status not in self.ALLOWED_STATUSES:
            raise ValueError(f"Invalid status. Allowed: {', '.join(self.ALLOWED_STATUSES)}")
        # validate email uniqueness
        new_email = data.get('email')
        if new_email and new_email.lower() != customer.email.lower():
            existing = await self.repo.get_by_email(new_email)
            if existing:
                raise ValueError("Email already in use")
        updated = await self.repo.update(customer, **data)
        await self.repo.add_audit_log(actor_id, action='update_customer', resource=str(customer.id), detail=f"Updated fields: {', '.join(list(data.keys()))}")
        await self.repo.add_timeline_entry(customer, type='updated', payload=f"Updated by {actor_id}", actor_id=actor_id)
        return updated

    async def archive_customer(self, customer_id: str, actor_id: Optional[str] = None) -> bool:
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return False
        await self.repo.archive(customer)
        await self.repo.add_audit_log(actor_id, action='archive_customer', resource=str(customer.id), detail='archived')
        await self.repo.add_timeline_entry(customer, type='archive', payload='archived', actor_id=actor_id)
        return True

    async def restore_customer(self, customer_id: str, actor_id: Optional[str] = None) -> bool:
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return False
        await self.repo.restore(customer)
        await self.repo.add_audit_log(actor_id, action='restore_customer', resource=str(customer.id), detail='restored')
        await self.repo.add_timeline_entry(customer, type='restore', payload='restored', actor_id=actor_id)
        return True

    async def delete_customer(self, customer_id: str, force: bool = False, actor_id: Optional[str] = None) -> bool:
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return False
        if force:
            await self.repo.delete(customer)
            await self.repo.add_audit_log(actor_id, action='delete_customer', resource=str(customer.id), detail='deleted (hard)')
        else:
            await self.repo.archive(customer)
            await self.repo.add_audit_log(actor_id, action='delete_customer', resource=str(customer.id), detail='archived (soft)')
        return True

    async def list_customers(self, page:int=1, size:int=10, search: Optional[str]=None, country: Optional[str]=None, tag: Optional[str]=None, archived: Optional[bool]=None, status: Optional[str]=None, tax_id: Optional[str]=None, sort_by:str='created_at', sort_order:str='desc') -> Tuple[List, int]:
        return await self.repo.list(page=page, size=size, search=search, country=country, tag=tag, archived=archived, status=status, tax_id=tax_id, sort_by=sort_by, sort_order=sort_order)

    # tags
    async def add_tag(self, customer_id: str, name: str, actor_id: Optional[str] = None):
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return None
        tag = await self.repo.attach_tag(customer, name)
        await self.repo.add_audit_log(actor_id, action='add_tag', resource=str(customer.id), detail=f"tag:{tag.name}")
        await self.repo.add_timeline_entry(customer, type='tag_added', payload=tag.name, actor_id=actor_id)
        return tag

    async def remove_tag(self, customer_id: str, tag_id: str, actor_id: Optional[str] = None) -> bool:
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return False
        ok = await self.repo.remove_tag(customer, tag_id)
        if ok:
            await self.repo.add_audit_log(actor_id, action='remove_tag', resource=str(customer.id), detail=f"tag_removed:{tag_id}")
            await self.repo.add_timeline_entry(customer, type='tag_removed', payload=tag_id, actor_id=actor_id)
        return ok

    # notes
    async def add_note(self, customer_id: str, body: str, author_id: Optional[str] = None):
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return None
        note = await self.repo.add_note(customer, body, author_id)
        await self.repo.add_audit_log(author_id, action='add_note', resource=str(customer.id), detail=f"note:{note.id}")
        await self.repo.add_timeline_entry(customer, type='note_added', payload=note.body, actor_id=author_id)
        return note

    async def list_notes(self, customer_id: str):
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return []
        return await self.repo.list_notes(customer)

    # documents
    async def upload_document(self, customer_id: str, upload: UploadFile, uploaded_by: Optional[str] = None, storage_root: str = 'uploads'):
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return None
        # save file
        path, size = await save_upload_file(upload, storage_root, prefix=str(customer.id))
        doc = await self.repo.add_document(customer, filename=upload.filename, path=path, mimetype=upload.content_type or 'application/octet-stream', size=size, uploaded_by=uploaded_by)
        # note: size can be filled by save_upload_file if desired
        await self.repo.add_audit_log(uploaded_by, action='upload_document', resource=str(customer.id), detail=f"file:{upload.filename}")
        await self.repo.add_timeline_entry(customer, type='document_uploaded', payload=upload.filename, actor_id=uploaded_by)
        return doc

    async def list_documents(self, customer_id: str):
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            return []
        return await self.repo.list_documents(customer)

    # bulk import/export
    async def bulk_import_csv(self, file_bytes: bytes, actor_id: Optional[str] = None) -> dict:
        rows = parse_csv_bytes(file_bytes)
        created, updated, errors = await self.repo.bulk_create_from_list(rows)
        await self.repo.add_audit_log(actor_id, action='bulk_import_customers', resource='customers', detail=f"created:{created},updated:{updated},errors:{len(errors)}")
        return {"created": created, "updated": updated, "errors": errors}

    async def export_csv(self, filters: dict, actor_id: Optional[str] = None) -> bytes:
        # simple export: fetch all matching without pagination
        page = 1
        size = 10000
        items, total = await self.repo.list(page=page, size=size, search=filters.get('search'), country=filters.get('country'), tag=filters.get('tag'), archived=filters.get('archived'), status=filters.get('status'), tax_id=filters.get('tax_id'))
        rows = []
        for c in items:
            rows.append({
                'id': str(c.id), 'name': c.name, 'email': c.email, 'phone': c.phone or '', 'country': c.country or '', 'billing_address': c.billing_address or '', 'shipping_address': c.shipping_address or '', 'tax_id': c.tax_id or ''
            })
        data = generate_csv_bytes(rows)
        await self.repo.add_audit_log(actor_id, action='export_customers_csv', resource='customers', detail=f"rows:{len(rows)}")
        return data

    async def export_excel(self, filters: dict, actor_id: Optional[str] = None) -> bytes:
        page = 1
        size = 10000
        items, total = await self.repo.list(page=page, size=size, search=filters.get('search'), country=filters.get('country'), tag=filters.get('tag'), archived=filters.get('archived'), status=filters.get('status'), tax_id=filters.get('tax_id'))
        rows = []
        for c in items:
            rows.append({
                'id': str(c.id), 'name': c.name, 'email': c.email, 'phone': c.phone or '', 'country': c.country or '', 'billing_address': c.billing_address or '', 'shipping_address': c.shipping_address or '', 'tax_id': c.tax_id or ''
            })
        data = generate_excel_bytes(rows)
        await self.repo.add_audit_log(actor_id, action='export_customers_xlsx', resource='customers', detail=f"rows:{len(rows)}")
        return data

    async def export_excel_to_file(self, filters: dict, dest_path: str, actor_id: Optional[str] = None):
        """Export customers to an XLSX file at dest_path. This runs synchronously and may be invoked in a background task."""
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        page = 1
        page_size = 1000
        wrote_header = False
        total_rows = 0
        while True:
            items, total = await self.repo.list(page=page, size=page_size, search=filters.get('search'), country=filters.get('country'), tag=filters.get('tag'), archived=filters.get('archived'), status=filters.get('status'), tax_id=filters.get('tax_id'))
            if not items:
                break
            for c in items:
                row = [str(c.id), c.name or '', c.email or '', c.phone or '', c.country or '', c.billing_address or '', c.shipping_address or '', c.tax_id or '']
                if not wrote_header:
                    headers = ['id','name','email','phone','country','billing_address','shipping_address','tax_id']
                    ws.append(headers)
                    wrote_header = True
                ws.append(row)
                total_rows += 1
            page += 1
        # ensure directory exists
        import os
        os.makedirs(os.path.dirname(dest_path), exist_ok=True)
        wb.save(dest_path)
        await self.repo.add_audit_log(actor_id, action='export_customers_xlsx_file', resource=dest_path, detail=f"rows:{total_rows}")
        return dest_path

