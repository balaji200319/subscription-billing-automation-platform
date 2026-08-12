import os
os.environ.setdefault('DATABASE_URL', 'sqlite+aiosqlite:///:memory:')
os.environ.setdefault('REDIS_URL', 'redis://localhost:6379/0')

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta

from app.db.session import Base
from app.repositories.customer_repository import CustomerRepository
from app.repositories.invoice_repository import InvoiceRepository
from app.services.plan_service import PlanService
from app.services.subscription_service import SubscriptionService
from app.schemas.plan import PlanCreate


@pytest_asyncio.fixture(scope='module')
async def engine():
    engine = create_async_engine('sqlite+aiosqlite:///:memory:', future=True, echo=False)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def session(engine):
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        yield session


@pytest.mark.asyncio
async def test_proration_preview_and_adjustment_invoice(session):
    customer_repo = CustomerRepository(session)
    customer = await customer_repo.create(name='Proration User', email='proration@example.com')
    assert customer.id

    plan_service = PlanService(session)
    old_plan = await plan_service.create_plan(PlanCreate(
        name='Starter',
        slug='starter-prorate',
        description='Starter plan for proration tests',
        price=20.00,
        setup_fee=0.00,
        billing_cycle='monthly',
        trial_days=0,
        active=True,
        visibility='public',
        feature_limits={'projects': 3},
        user_limit=3,
        storage_limit=10,
        api_limit=1000,
        addons=['support'],
        optional_features=['basic'],
    ))
    new_plan = await plan_service.create_plan(PlanCreate(
        name='Pro',
        slug='pro-prorate',
        description='Pro plan for proration tests',
        price=50.00,
        setup_fee=0.00,
        billing_cycle='monthly',
        trial_days=0,
        active=True,
        visibility='public',
        feature_limits={'projects': 10},
        user_limit=10,
        storage_limit=100,
        api_limit=10000,
        addons=['priority_support'],
        optional_features=['analytics'],
    ))
    subscription_service = SubscriptionService(session)
    subscription = await subscription_service.create_subscription(customer.id, old_plan.id, trial_days=0)
    assert subscription.id is not None

    preview = await subscription_service.preview_proration(subscription.id, new_plan.id)
    assert preview['change_type'] == 'upgrade'
    assert preview['debit'] > 0
    assert preview['credit'] == 0
    assert preview['total_adjustment'] >= preview['debit']

    ok = await subscription_service.change_plan(subscription.id, new_plan.id, actor_id=None)
    assert ok
    assert str(subscription.plan_id) == str(new_plan.id)

    invoice_repo = InvoiceRepository(session)
    invoices = await invoice_repo.list(customer_id=customer.id, limit=10, offset=0)
    assert len(invoices) > 0
    adjustment_invoice = next((inv for inv in invoices if str(inv.subscription_id) == str(subscription.id)), None)
    assert adjustment_invoice is not None
    assert float(adjustment_invoice.total) == float(preview['total_adjustment'])
