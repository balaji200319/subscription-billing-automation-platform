from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List
from datetime import datetime
from uuid import UUID

class CustomerCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    email: EmailStr
    phone: Optional[str] = None
    billing_address: Optional[str] = None
    shipping_address: Optional[str] = None
    country: Optional[str] = None
    tax_id: Optional[str] = None
    company_type: Optional[str] = None

class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    billing_address: Optional[str] = None
    shipping_address: Optional[str] = None
    country: Optional[str] = None
    tax_id: Optional[str] = None
    company_type: Optional[str] = None
    status: Optional[str] = None

class TagOut(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    created_at: Optional[datetime]

    class Config:
        orm_mode = True

class NoteOut(BaseModel):
    id: UUID
    customer_id: UUID
    author_id: Optional[UUID] = None
    body: str
    created_at: Optional[datetime]

    class Config:
        orm_mode = True

class DocumentOut(BaseModel):
    id: UUID
    customer_id: UUID
    filename: str
    path: str
    mimetype: Optional[str]
    size: Optional[int]
    uploaded_by: Optional[UUID] = None
    uploaded_at: Optional[datetime]

    class Config:
        orm_mode = True

class CustomerOut(BaseModel):
    id: UUID
    name: str
    email: EmailStr
    phone: Optional[str]
    billing_address: Optional[str]
    shipping_address: Optional[str]
    country: Optional[str]
    tax_id: Optional[str]
    company_type: Optional[str]
    status: Optional[str]
    archived: Optional[bool]
    created_at: Optional[datetime]
    tags: Optional[List[TagOut]] = []

    class Config:
        orm_mode = True
