from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from datetime import datetime

class PlanFeatureOut(BaseModel):
    key: str
    name: str
    description: Optional[str]
    limit: Optional[int]
    unit: Optional[str]

    class Config:
        orm_mode = True

class PlanAddonOut(BaseModel):
    code: str
    name: str
    description: Optional[str]
    price: float

    class Config:
        orm_mode = True

class PlanCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    slug: str = Field(..., min_length=1, max_length=100)
    description: Optional[str]
    price: float
    setup_fee: Optional[float] = 0.0
    billing_cycle: str = Field(..., min_length=1, max_length=20)  # monthly, yearly, etc.
    trial_days: Optional[int] = 0
    active: Optional[bool] = True
    archived: Optional[bool] = False
    visibility: Optional[str] = "public"
    feature_limits: Optional[Dict[str, Any]] = Field(default_factory=dict)
    features: Optional[List[Dict[str, Any]]] = Field(default_factory=list)
    user_limit: Optional[int] = None
    storage_limit: Optional[int] = None
    api_limit: Optional[int] = None
    api_usage_price: Optional[float] = 0.0
    storage_usage_price: Optional[float] = 0.0
    email_usage_price: Optional[float] = 0.0
    sms_usage_price: Optional[float] = 0.0
    active_user_price: Optional[float] = 0.0
    seat_price: Optional[float] = 0.0
    addons: Optional[List[Any]] = Field(default_factory=list)
    optional_features: Optional[List[Any]] = Field(default_factory=list)

class PlanUpdate(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    description: Optional[str] = None
    price: Optional[float] = None
    setup_fee: Optional[float] = None
    billing_cycle: Optional[str] = None
    trial_days: Optional[int] = None
    active: Optional[bool] = None
    archived: Optional[bool] = None
    visibility: Optional[str] = None
    feature_limits: Optional[Dict[str, Any]] = None
    features: Optional[List[Dict[str, Any]]] = None
    user_limit: Optional[int] = None
    storage_limit: Optional[int] = None
    api_limit: Optional[int] = None
    api_usage_price: Optional[float] = None
    storage_usage_price: Optional[float] = None
    email_usage_price: Optional[float] = None
    sms_usage_price: Optional[float] = None
    active_user_price: Optional[float] = None
    seat_price: Optional[float] = None
    addons: Optional[List[Any]] = None
    optional_features: Optional[List[Any]] = None

class PlanClone(BaseModel):
    name: Optional[str] = None
    slug: Optional[str] = None
    active: Optional[bool] = True
    api_usage_price: Optional[float] = None
    storage_usage_price: Optional[float] = None
    email_usage_price: Optional[float] = None
    sms_usage_price: Optional[float] = None
    active_user_price: Optional[float] = None
    seat_price: Optional[float] = None
    features: Optional[List[Dict[str, Any]]] = None
    addons: Optional[List[Any]] = None

class PlanVersionOut(BaseModel):
    id: str
    plan_id: str
    version: int
    name: str
    slug: str
    description: Optional[str]
    price: float
    setup_fee: float
    billing_cycle: str
    trial_days: int
    active: bool
    archived: bool
    visibility: str
    feature_limits: Optional[Dict[str, Any]]
    features: Optional[List[Dict[str, Any]]]
    user_limit: Optional[int]
    storage_limit: Optional[int]
    api_limit: Optional[int]
    addons: Optional[List[Any]]
    optional_features: Optional[List[Any]]
    created_at: Optional[datetime]

    class Config:
        orm_mode = True

class PlanOut(BaseModel):
    id: str
    name: str
    slug: str
    description: Optional[str]
    price: float
    setup_fee: float
    billing_cycle: str
    trial_days: int
    active: bool
    archived: bool
    visibility: str
    version: int
    feature_limits: Optional[Dict[str, Any]]
    features: Optional[List[PlanFeatureOut]]
    user_limit: Optional[int]
    storage_limit: Optional[int]
    api_limit: Optional[int]
    api_usage_price: Optional[float]
    storage_usage_price: Optional[float]
    email_usage_price: Optional[float]
    sms_usage_price: Optional[float]
    active_user_price: Optional[float]
    seat_price: Optional[float]
    addons: Optional[List[PlanAddonOut]]
    optional_features: Optional[List[Any]]
    created_at: Optional[datetime]

    class Config:
        orm_mode = True
