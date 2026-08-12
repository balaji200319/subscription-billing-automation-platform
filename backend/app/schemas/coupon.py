from pydantic import BaseModel, Field, validator
from typing import Optional
from datetime import datetime

class CouponCreate(BaseModel):
    code: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    discount_type: str = Field('percentage', pattern='^(percentage|fixed)$')
    discount_value: float = Field(..., ge=0)
    recurring: Optional[bool] = False
    active: Optional[bool] = True
    customer_id: Optional[str] = None
    plan_id: Optional[str] = None
    expires_at: Optional[datetime] = None
    max_redemptions: Optional[int] = Field(None, ge=0)
    max_redemptions_per_customer: Optional[int] = Field(None, ge=0)

    @validator('code')
    def normalize_code(cls, v):
        return v.strip().upper()

class CouponUpdate(BaseModel):
    code: Optional[str] = Field(None, min_length=1, max_length=100)
    description: Optional[str] = None
    discount_type: Optional[str] = Field(None, pattern='^(percentage|fixed)$')
    discount_value: Optional[float] = Field(None, ge=0)
    recurring: Optional[bool] = None
    active: Optional[bool] = None
    customer_id: Optional[str] = None
    plan_id: Optional[str] = None
    expires_at: Optional[datetime] = None
    max_redemptions: Optional[int] = Field(None, ge=0)
    max_redemptions_per_customer: Optional[int] = Field(None, ge=0)

    @validator('code')
    def normalize_code(cls, v):
        if v is None:
            return v
        return v.strip().upper()

class CouponOut(BaseModel):
    id: str
    code: str
    description: Optional[str]
    discount_type: str
    discount_value: float
    recurring: bool
    active: bool
    customer_id: Optional[str]
    plan_id: Optional[str]
    expires_at: Optional[datetime]
    max_redemptions: Optional[int]
    max_redemptions_per_customer: Optional[int]
    created_at: Optional[datetime]

    class Config:
        orm_mode = True

class CouponRedemptionOut(BaseModel):
    id: str
    coupon_id: str
    customer_id: Optional[str]
    plan_id: Optional[str]
    subscription_id: Optional[str]
    invoice_id: Optional[str]
    discount_amount: float
    redeemed_at: Optional[datetime]

    class Config:
        orm_mode = True

class CouponApply(BaseModel):
    coupon_code: str = Field(..., min_length=1, max_length=100)

    @validator('coupon_code')
    def normalize_code(cls, v):
        return v.strip().upper()
