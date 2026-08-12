from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class UsageRecordCreate(BaseModel):
    customer_id: str
    subscription_id: str
    metric: str = Field(..., min_length=1, max_length=50)
    quantity: float = Field(..., ge=0)
    unit_price: Optional[float] = 0.0
    description: Optional[str] = None
    recorded_at: Optional[datetime] = None

class UsageRecordOut(BaseModel):
    id: str
    customer_id: str
    subscription_id: str
    metric: str
    quantity: float
    unit_price: float
    amount: float
    billed: bool
    invoice_id: Optional[str]
    recorded_at: Optional[datetime]
    description: Optional[str]

    class Config:
        orm_mode = True

class UsageSummaryOut(BaseModel):
    metric: str
    records: int
    total_quantity: float
    total_amount: float

    class Config:
        orm_mode = True
