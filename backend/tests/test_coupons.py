import os
import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from datetime import datetime, timedelta

os.environ.setdefault('DATABASE_URL', 'sqlite+aiosqlite:///:memory:')
os.environ.setdefault('REDIS_URL', 'redis://localhost:6379/0')

from app.db.session import Base
from app.repositories.customer_repository import CustomerRepository
from app.services.plan_service import PlanService
from app.services.coupon_service import CouponService
from app.services.subscription_service import SubscriptionService
from app.schemas.plan import PlanCreate
from app.schemas.coupon import CouponCreate, CouponUpdate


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
async def test_coupon_lifecycle_and_redemption(session):
    customer_repo = CustomerRepository(session)
    customer = await customer_repo.create(name='Test User', email='coupon-test@example.com')
    assert customer.id is not None

    plan_service = PlanService(session)
    plan = await plan_service.create_plan(
        PlanCreate(
            name='Coupon Plan',
            slug='coupon-plan',
            description='Plan for coupon testing',
            price=29.99,
            setup_fee=0,
            billing_cycle='monthly',
            trial_days=0,
            active=True,
            visibility='public',
            feature_limits={'users': 5},
            user_limit=5,
            storage_limit=50,
            api_limit=1000,
            addons=['support'],
            optional_features=['reporting'],
        )
    )
    assert plan.id is not None

    coupon_service = CouponService(session)
    coupon = await coupon_service.create_coupon(
        CouponCreate(
            code='SAVE20',
            description='20% off first invoice',
            discount_type='percentage',
            discount_value=20.0,
            recurring=False,
            active=True,
            expires_at=datetime.utcnow() + timedelta(days=1),
            max_redemptions=10,
            max_redemptions_per_customer=1,
        )
    )
    assert coupon.code == 'SAVE20'
    assert coupon.active is True

    subscription_service = SubscriptionService(session)
    subscription = await subscription_service.create_subscription(customer.id, plan.id, trial_days=0, coupon_code='SAVE20')
    assert subscription.id is not None
    assert subscription.coupon_id == coupon.id

    # create a redemption record to simulate invoice application
    redemption = await coupon_service.repo.add_redemption(
        coupon_id=coupon.id,
        customer_id=customer.id,
        plan_id=plan.id,
        subscription_id=subscription.id,
        invoice_id=None,
        discount_amount=5.99,
    )
    assert redemption.id is not None
    assert float(redemption.discount_amount) == 5.99

    redemptions = await coupon_service.get_redemptions(coupon.id)
    assert len(redemptions) == 1
    assert float(redemptions[0].discount_amount) == 5.99

    updated_coupon = await coupon_service.update_coupon(coupon.id, CouponUpdate(description='Updated description', active=False))
    assert updated_coupon.active is False
    assert updated_coupon.description == 'Updated description'
