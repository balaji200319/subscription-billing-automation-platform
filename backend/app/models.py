import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import (
    Column,
    String,
    Integer,
    Boolean,
    DateTime,
    ForeignKey,
    Numeric,
    Text,
    Enum,
    JSON,
    UniqueConstraint,
    Index,
)
from sqlalchemy import Uuid as UUID
from sqlalchemy.orm import relationship
from app.db.session import Base
import enum

class SubscriptionStatus(str, enum.Enum):
    active = "active"
    past_due = "past_due"
    cancelled = "cancelled"
    trialing = "trialing"
    paused = "paused"

# Users, Roles, Permissions
class Role(Base):
    __tablename__ = "roles"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), unique=True, nullable=False)
    description = Column(String(255))

class Permission(Base):
    __tablename__ = "permissions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(String(255))

class User(Base):
    __tablename__ = "users"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    name = Column(String(255), nullable=True)
    hashed_password = Column(String(255), nullable=False)
    is_active = Column(Boolean, default=True)
    two_factor_enabled = Column(Boolean, default=False)
    two_factor_secret = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class UserRole(Base):
    __tablename__ = "user_roles"
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="CASCADE"), nullable=False)


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    token = Column(Text, nullable=False, unique=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
    revoked = Column(Boolean, default=False)


# Customers
class Customer(Base):
    __tablename__ = "customers"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, index=True)
    phone = Column(String(50))
    billing_address = Column(Text)
    shipping_address = Column(Text)
    country = Column(String(100))
    tax_id = Column(String(100))
    company_type = Column(String(100))
    status = Column(String(50), default="active")
    archived = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Customer preferences for portal
    billing_preferences = Column(JSON, default=dict)  # e.g., invoice_delivery: email/pdf, preferred_currency
    notification_preferences = Column(JSON, default=dict)  # e.g., email: true, in_app: true

    subscriptions = relationship("Subscription", back_populates="customer")
    # relationships
    tags = relationship("Tag", secondary="customer_tag_rel", back_populates="customers")
    notes = relationship("CustomerNote", back_populates="customer")
    documents = relationship("CustomerDocument", back_populates="customer")
    timeline = relationship("ActivityTimeline", back_populates="customer")

# Organizations & Tenancy
class Organization(Base):
    __tablename__ = "organizations"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(150), nullable=False, unique=True)
    domain = Column(String(255), nullable=True)
    billing_account_id = Column(UUID(as_uuid=True), nullable=True)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(50), default="active")
    settings = Column(JSON, default=dict)
    metadata_json = Column(JSON, default=dict)
    logo_path = Column(String(1024), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    tenants = relationship("Tenant", back_populates="organization")

class Tenant(Base):
    __tablename__ = "tenants"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    slug = Column(String(150), nullable=False)
    default_locale = Column(String(10), default="en")
    default_timezone = Column(String(64), default="UTC")
    settings = Column(JSON, default=dict)
    status = Column(String(50), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)

    organization = relationship("Organization", back_populates="tenants")
    workspaces = relationship("Workspace", back_populates="tenant")

class Workspace(Base):
    __tablename__ = "workspaces"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    default_locale = Column(String(10), nullable=True)
    settings = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow)

    tenant = relationship("Tenant", back_populates="workspaces")

class TeamMember(Base):
    __tablename__ = "team_members"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    role_id = Column(UUID(as_uuid=True), ForeignKey("roles.id", ondelete="SET NULL"), nullable=True)
    invited_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    status = Column(String(50), default="active")
    created_at = Column(DateTime, default=datetime.utcnow)

    tenant = relationship("Tenant")
    user = relationship("User", foreign_keys=[user_id])
    role = relationship("Role", foreign_keys=[role_id])

class CompanyProfile(Base):
    __tablename__ = "company_profiles"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    organization_id = Column(UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False)
    legal_name = Column(String(255), nullable=True)
    vat_number = Column(String(128), nullable=True)
    address = Column(Text, nullable=True)
    phone = Column(String(50), nullable=True)
    contact_email = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    organization = relationship("Organization")

class TenantAuditLog(Base):
    __tablename__ = "tenant_audit_logs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="SET NULL"), nullable=True)
    actor_id = Column(UUID(as_uuid=True), nullable=True)
    action = Column(String(255), nullable=False)
    resource = Column(String(255))
    detail = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)


# Customer tags (many-to-many)
class Tag(Base):
    __tablename__ = "tags"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    description = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    customers = relationship("Customer", secondary="customer_tag_rel", back_populates="tags")


class CustomerTagRel(Base):
    __tablename__ = "customer_tag_rel"
    id = Column(Integer, primary_key=True, autoincrement=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    tag_id = Column(UUID(as_uuid=True), ForeignKey("tags.id", ondelete="CASCADE"), nullable=False)


# Customer notes
class CustomerNote(Base):
    __tablename__ = "customer_notes"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    author_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    body = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="notes")


# Customer documents
class CustomerDocument(Base):
    __tablename__ = "customer_documents"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    filename = Column(String(255), nullable=False)
    path = Column(String(1024), nullable=False)
    mimetype = Column(String(100))
    size = Column(Integer)
    uploaded_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="documents")


# Activity timeline entries
class ActivityTimeline(Base):
    __tablename__ = "activity_timeline"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    actor_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    type = Column(String(100))
    payload = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    customer = relationship("Customer", back_populates="timeline")

# Plans
class Plan(Base):
    __tablename__ = "plans"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    price = Column(Numeric(10,2), nullable=False)
    setup_fee = Column(Numeric(10,2), default=0)
    billing_cycle = Column(String(20), nullable=False)  # monthly, yearly, etc.
    trial_days = Column(Integer, default=0)
    active = Column(Boolean, default=True)
    archived = Column(Boolean, default=False)
    visibility = Column(String(20), default="public")
    version = Column(Integer, default=1)
    feature_limits = Column(JSON, default=dict)
    user_limit = Column(Integer, nullable=True)
    storage_limit = Column(Integer, nullable=True)
    api_limit = Column(Integer, nullable=True)
    api_usage_price = Column(Numeric(10,2), default=0)
    storage_usage_price = Column(Numeric(10,2), default=0)
    email_usage_price = Column(Numeric(10,2), default=0)
    sms_usage_price = Column(Numeric(10,2), default=0)
    active_user_price = Column(Numeric(10,2), default=0)
    seat_price = Column(Numeric(10,2), default=0)
    addons = Column(JSON, default=list)
    optional_features = Column(JSON, default=list)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=True)

    versions = relationship("PlanVersion", back_populates="plan", cascade="all, delete-orphan")
    features = relationship("PlanFeature", back_populates="plan", cascade="all, delete-orphan")
    addons_rel = relationship("PlanAddon", back_populates="plan", cascade="all, delete-orphan")
    audit_logs = relationship("PlanAuditLog", back_populates="plan", cascade="all, delete-orphan")


class PlanVersion(Base):
    __tablename__ = "plan_versions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="CASCADE"), nullable=False)
    version = Column(Integer, nullable=False)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), nullable=False)
    description = Column(Text)
    price = Column(Numeric(10,2), nullable=False)
    setup_fee = Column(Numeric(10,2), default=0)
    billing_cycle = Column(String(20), nullable=False)
    trial_days = Column(Integer, default=0)
    active = Column(Boolean, default=True)
    archived = Column(Boolean, default=False)
    visibility = Column(String(20), default="public")
    feature_limits = Column(JSON, default=dict)
    user_limit = Column(Integer, nullable=True)
    storage_limit = Column(Integer, nullable=True)
    api_limit = Column(Integer, nullable=True)
    api_usage_price = Column(Numeric(10,2), default=0)
    storage_usage_price = Column(Numeric(10,2), default=0)
    email_usage_price = Column(Numeric(10,2), default=0)
    sms_usage_price = Column(Numeric(10,2), default=0)
    active_user_price = Column(Numeric(10,2), default=0)
    seat_price = Column(Numeric(10,2), default=0)
    addons = Column(JSON, default=list)
    optional_features = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)

    plan = relationship("Plan", back_populates="versions")


class PlanFeature(Base):
    __tablename__ = "plan_features"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="CASCADE"), nullable=False)
    key = Column(String(100), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    limit = Column(Integer, nullable=True)
    unit = Column(String(50), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    plan = relationship("Plan", back_populates="features")


class PlanAddon(Base):
    __tablename__ = "plan_addons"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="CASCADE"), nullable=False)
    code = Column(String(100), nullable=False)
    name = Column(String(255), nullable=False)
    price = Column(Numeric(10,2), nullable=False, default=0)
    description = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    plan = relationship("Plan", back_populates="addons_rel")


class PlanAuditLog(Base):
    __tablename__ = "plan_audit_logs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="SET NULL"), nullable=True)
    actor_id = Column(UUID(as_uuid=True), nullable=True)
    action = Column(String(255), nullable=False)
    detail = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)

    plan = relationship("Plan", back_populates="audit_logs", foreign_keys=[plan_id])

# Coupons and discounts
class Coupon(Base):
    __tablename__ = "coupons"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(100), nullable=False, unique=True, index=True)
    description = Column(Text)
    discount_type = Column(String(20), nullable=False, default='percentage')  # percentage or fixed
    discount_value = Column(Numeric(10,2), nullable=False, default=0)
    recurring = Column(Boolean, default=False)
    active = Column(Boolean, default=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="SET NULL"), nullable=True)
    expires_at = Column(DateTime, nullable=True)
    max_redemptions = Column(Integer, nullable=True)
    max_redemptions_per_customer = Column(Integer, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    redemptions = relationship("CouponRedemption", back_populates="coupon")
    subscriptions = relationship("Subscription", back_populates="coupon")

class CouponRedemption(Base):
    __tablename__ = "coupon_redemptions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    coupon_id = Column(UUID(as_uuid=True), ForeignKey("coupons.id", ondelete="CASCADE"), nullable=False)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="SET NULL"), nullable=True)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id", ondelete="SET NULL"), nullable=True)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True)
    discount_amount = Column(Numeric(10,2), default=0)
    redeemed_at = Column(DateTime, default=datetime.utcnow)

    coupon = relationship("Coupon", back_populates="redemptions")

# Subscriptions
class Subscription(Base):
    __tablename__ = "subscriptions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    plan_id = Column(UUID(as_uuid=True), ForeignKey("plans.id", ondelete="SET NULL"), nullable=True)
    coupon_id = Column(UUID(as_uuid=True), ForeignKey("coupons.id", ondelete="SET NULL"), nullable=True)
    status = Column(Enum(SubscriptionStatus), default=SubscriptionStatus.trialing)
    trial_end = Column(DateTime, nullable=True)
    start_date = Column(DateTime, default=datetime.utcnow)
    end_date = Column(DateTime, nullable=True)
    auto_renew = Column(Boolean, default=True)
    cancel_at_period_end = Column(Boolean, default=False)

    customer = relationship("Customer", back_populates="subscriptions")
    billing_cycles = relationship("BillingCycle", back_populates="subscription")
    coupon = relationship("Coupon", back_populates="subscriptions")

# Billing cycles
class BillingCycle(Base):
    __tablename__ = "billing_cycles"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False)
    period_start = Column(DateTime, nullable=False)
    period_end = Column(DateTime, nullable=False)
    due_date = Column(DateTime, nullable=False)
    invoiced = Column(Boolean, default=False)

    subscription = relationship("Subscription", back_populates="billing_cycles")

# Invoices
class Invoice(Base):
    __tablename__ = "invoices"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_number = Column(String(50), unique=True, nullable=False, index=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id", ondelete="SET NULL"), nullable=True)
    coupon_id = Column(UUID(as_uuid=True), ForeignKey("coupons.id", ondelete="SET NULL"), nullable=True)
    issued_at = Column(DateTime, default=datetime.utcnow)
    due_date = Column(DateTime, nullable=True)
    subtotal = Column(Numeric(10,2), default=0)
    tax = Column(Numeric(10,2), default=0)
    discount = Column(Numeric(10,2), default=0)
    total = Column(Numeric(10,2), default=0)
    status = Column(String(50), default="pending")
    items = relationship("InvoiceItem", back_populates="invoice")
    coupon = relationship("Coupon")
    # Path to generated PDF/receipt for download in portal
    pdf_path = Column(String(1024), nullable=True)

# Invoice items
class InvoiceItem(Base):
    __tablename__ = "invoice_items"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="CASCADE"), nullable=False)
    description = Column(String(255), nullable=False)
    quantity = Column(Integer, default=1)
    unit_price = Column(Numeric(10,2), nullable=False)
    total = Column(Numeric(10,2), nullable=False)

    invoice = relationship("Invoice", back_populates="items")

class UsageRecord(Base):
    __tablename__ = "usage_records"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id", ondelete="CASCADE"), nullable=False)
    metric = Column(String(50), nullable=False)
    quantity = Column(Numeric(12,4), nullable=False, default=0)
    unit_price = Column(Numeric(10,2), default=0)
    amount = Column(Numeric(10,2), nullable=False, default=0)
    billed = Column(Boolean, default=False)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True)
    recorded_at = Column(DateTime, default=datetime.utcnow)
    description = Column(String(255), nullable=True)

    subscription = relationship("Subscription")
    invoice = relationship("Invoice")

# Payments
class Payment(Base):
    __tablename__ = "payments"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_id = Column(UUID(as_uuid=True), ForeignKey("invoices.id", ondelete="SET NULL"), nullable=True)
    amount = Column(Numeric(10,2), nullable=False)
    currency = Column(String(10), default="USD")
    status = Column(String(50), default="pending")  # pending, succeeded, failed, refunded
    provider = Column(String(50))
    provider_txn_id = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)

# Saved payment methods (tokens)
class PaymentMethod(Base):
    __tablename__ = "payment_methods"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    provider = Column(String(50), nullable=False)  # stripe, razorpay, paypal
    provider_customer_id = Column(String(255), nullable=True)
    token = Column(String(512), nullable=False)  # opaque token or provider method id
    card_brand = Column(String(50), nullable=True)
    last4 = Column(String(10), nullable=True)
    exp_month = Column(Integer, nullable=True)
    exp_year = Column(Integer, nullable=True)
    is_default = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

# Payment retries
class PaymentRetry(Base):
    __tablename__ = "payment_retries"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    payment_id = Column(UUID(as_uuid=True), ForeignKey("payments.id", ondelete="CASCADE"), nullable=False)
    attempt = Column(Integer, default=1)
    last_attempt_at = Column(DateTime, nullable=True)
    next_attempt_at = Column(DateTime, nullable=True)
    status = Column(String(50), default="scheduled")

# Notifications
class Notification(Base):
    __tablename__ = "notifications"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    type = Column(String(100))
    payload = Column(Text)
    read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


# Email logs
class EmailLog(Base):
    __tablename__ = "email_logs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    to = Column(String(255), nullable=False)
    subject = Column(String(255))
    body = Column(Text)
    sent_at = Column(DateTime, nullable=True)
    status = Column(String(50), default="pending")


# Support ticketing (customer portal)
class SupportTicket(Base):
    __tablename__ = "support_tickets"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id", ondelete="SET NULL"), nullable=True)
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id", ondelete="SET NULL"), nullable=True)
    subject = Column(String(255), nullable=False)
    status = Column(String(50), default="open")  # open, pending, resolved, closed
    priority = Column(String(50), default="normal")
    assignee_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=True)

class SupportMessage(Base):
    __tablename__ = "support_messages"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id = Column(UUID(as_uuid=True), ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False)
    author_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    body = Column(Text, nullable=False)
    attachments = Column(JSON, default=list)
    created_at = Column(DateTime, default=datetime.utcnow)


# Audit logs
class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id = Column(UUID(as_uuid=True), nullable=True)
    action = Column(String(255), nullable=False)
    resource = Column(String(255))
    detail = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
# System settings
class SystemSetting(Base):
    __tablename__ = "system_settings"
    id = Column(Integer, primary_key=True, autoincrement=True)
    key = Column(String(255), unique=True, nullable=False)
    value = Column(Text)
    description = Column(String(255))
