from typing import List, Optional, Tuple
from sqlalchemy import select, func, desc, asc, and_, or_
from sqlalchemy.orm import selectinload
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Customer, Tag, CustomerTagRel, CustomerNote, CustomerDocument, ActivityTimeline
from sqlalchemy.exc import IntegrityError
import uuid
from uuid import UUID

class CustomerRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **data) -> Customer:
        c = Customer(**data)
        self.session.add(c)
        await self.session.commit()
        await self.session.refresh(c)
        await self.session.refresh(c, attribute_names=["tags"])
        return c

    async def get_by_id(self, customer_id: str) -> Optional[Customer]:
        q = select(Customer).options(selectinload(Customer.tags)).where(Customer.id == customer_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def get_by_email(self, email: str) -> Optional[Customer]:
        q = select(Customer).where(func.lower(Customer.email) == email.lower())
        res = await self.session.execute(q)
        return res.scalars().first()

    async def update(self, customer: Customer, **data) -> Customer:
        for k, v in data.items():
            if v is not None:
                setattr(customer, k, v)
        self.session.add(customer)
        await self.session.commit()
        await self.session.refresh(customer)
        return customer

    async def delete(self, customer: Customer) -> None:
        # hard delete
        await self.session.delete(customer)
        await self.session.commit()

    async def archive(self, customer: Customer) -> Customer:
        customer.archived = True
        self.session.add(customer)
        await self.session.commit()
        await self.session.refresh(customer)
        return customer

    async def restore(self, customer: Customer) -> Customer:
        customer.archived = False
        self.session.add(customer)
        await self.session.commit()
        await self.session.refresh(customer)
        return customer

    async def list(
        self,
        page: int = 1,
        size: int = 10,
        search: Optional[str] = None,
        country: Optional[str] = None,
        tag: Optional[str] = None,
        archived: Optional[bool] = None,
        status: Optional[str] = None,
        tax_id: Optional[str] = None,
        sort_by: str = 'created_at',
        sort_order: str = 'desc',
    ) -> Tuple[List[Customer], int]:
        q = select(Customer)
        filters = []
        if search:
            like = f"%{search}%"
            filters.append(or_(Customer.name.ilike(like), Customer.email.ilike(like)))
        if country:
            filters.append(func.lower(Customer.country) == country.lower())
        if status:
            filters.append(Customer.status == status)
        if tax_id:
            filters.append(Customer.tax_id == tax_id)
        if archived is not None:
            filters.append(Customer.archived == archived)
        if tag:
            # join via tag name
            q = q.join(Customer.tags)
            filters.append(func.lower(Tag.name) == tag.lower())
        if filters:
            q = q.where(and_(*filters))

        q = q.options(selectinload(Customer.tags))
        total_q = select(func.count()).select_from(q.subquery())
        # sorting
        col = getattr(Customer, sort_by, None) or Customer.created_at
        if sort_order == 'asc':
            q = q.order_by(asc(col))
        else:
            q = q.order_by(desc(col))
        # pagination
        offset = (page - 1) * size
        q = q.offset(offset).limit(size)
        total_res = await self.session.execute(total_q)
        total = total_res.scalar_one()
        res = await self.session.execute(q)
        items = res.scalars().all()
        return items, int(total)

    # tags
    async def get_or_create_tag(self, name: str) -> Tag:
        q = select(Tag).where(func.lower(Tag.name) == name.lower())
        res = await self.session.execute(q)
        tag = res.scalars().first()
        if tag:
            return tag
        tag = Tag(name=name)
        self.session.add(tag)
        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            res = await self.session.execute(select(Tag).where(func.lower(Tag.name) == name.lower()))
            return res.scalars().first()
        await self.session.refresh(tag)
        return tag

    async def attach_tag(self, customer: Customer, tag_name: str) -> Tag:
        tag = await self.get_or_create_tag(tag_name)
        if tag not in customer.tags:
            customer.tags.append(tag)
            self.session.add(customer)
            await self.session.commit()
            await self.session.refresh(customer)
        return tag

    async def remove_tag(self, customer: Customer, tag_id: str) -> bool:
        tag = next((t for t in customer.tags if str(t.id) == str(tag_id)), None)
        if not tag:
            return False
        customer.tags.remove(tag)
        self.session.add(customer)
        await self.session.commit()
        return True

    # notes
    async def add_note(self, customer: Customer, body: str, author_id: Optional[str] = None) -> CustomerNote:
        note = CustomerNote(customer_id=customer.id, body=body, author_id=author_id)
        self.session.add(note)
        await self.session.commit()
        await self.session.refresh(note)
        return note

    async def list_notes(self, customer: Customer, limit: int = 50) -> List[CustomerNote]:
        q = select(CustomerNote).where(CustomerNote.customer_id == customer.id).order_by(desc(CustomerNote.created_at)).limit(limit)
        res = await self.session.execute(q)
        return res.scalars().all()

    # documents (metadata only)
    async def add_document(self, customer: Customer, filename: str, path: str, mimetype: str, size: int, uploaded_by: Optional[str] = None) -> CustomerDocument:
        doc = CustomerDocument(customer_id=customer.id, filename=filename, path=path, mimetype=mimetype, size=size, uploaded_by=uploaded_by)
        self.session.add(doc)
        await self.session.commit()
        await self.session.refresh(doc)
        return doc

    async def list_documents(self, customer: Customer) -> List[CustomerDocument]:
        q = select(CustomerDocument).where(CustomerDocument.customer_id == customer.id).order_by(desc(CustomerDocument.uploaded_at))
        res = await self.session.execute(q)
        return res.scalars().all()

    # timeline
    async def _coerce_uuid(self, value: Optional[str]) -> Optional[uuid.UUID]:
        if value is None:
            return None
        if isinstance(value, uuid.UUID):
            return value
        try:
            return uuid.UUID(value)
        except ValueError:
            return None

    async def add_timeline_entry(self, customer: Customer, type: str, payload: str, actor_id: Optional[str] = None) -> ActivityTimeline:
        entry = ActivityTimeline(customer_id=customer.id, type=type, payload=payload, actor_id=await self._coerce_uuid(actor_id))
        self.session.add(entry)
        await self.session.commit()
        await self.session.refresh(entry)
        return entry

    async def add_audit_log(self, actor_id: Optional[str], action: str, resource: str, detail: str = ''):
        """Create an AuditLog entry."""
        from app.models import AuditLog
        log = AuditLog(actor_id=await self._coerce_uuid(actor_id), action=action, resource=resource, detail=detail)
        self.session.add(log)
        await self.session.commit()
        await self.session.refresh(log)
        return log

    async def bulk_create_from_list(self, data_list: List[dict]) -> Tuple[int, int, List[str]]:
        created = 0
        updated = 0
        errors: List[str] = []
        for idx, row in enumerate(data_list, start=1):
            try:
                existing = None
                email = row.get('email')
                if email:
                    existing = await self.get_by_email(email)
                if existing:
                    await self.update(existing, **row)
                    updated += 1
                else:
                    await self.create(**row)
                    created += 1
            except Exception as e:
                errors.append(f"row {idx}: {str(e)}")
        return created, updated, errors
