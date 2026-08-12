from pydantic import BaseModel, EmailStr
from typing import Optional
from datetime import datetime
from uuid import UUID

class Token(BaseModel):
    access_token: str
    refresh_token: Optional[str]
    token_type: str = "bearer"

class TokenPayload(BaseModel):
    sub: Optional[str]
    exp: Optional[int]

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: Optional[str] = None

class UserOut(BaseModel):
    id: UUID
    email: EmailStr
    name: Optional[str] = None
    is_active: bool
    created_at: Optional[datetime]

    class Config:
        orm_mode = True
