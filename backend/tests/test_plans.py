import json
import pytest
import pytest_asyncio
pytest_plugins = ["pytest_asyncio"]
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from app.db.session import Base
from app.services.plan_service import PlanService
from app.schemas.plan import PlanCreate, PlanUpdate, PlanClone
from app.core.csv_utils import parse_csv_bytes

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
async def test_plan_lifecycle_and_versioning(session):
    svc = PlanService(session)
    payload = PlanCreate(
        name='Starter',
        slug='starter',
        description='A starter tier',
        price=19.99,
        setup_fee=9.99,
        billing_cycle='monthly',
        trial_days=14,
        active=True,
        visibility='public',
        feature_limits={'projects': 3},
        user_limit=5,
        storage_limit=10,
        api_limit=1000,
        addons=['support'],
        optional_features=['analytics'],
    )

    plan = await svc.create_plan(payload)
    assert plan.id is not None
    assert plan.version == 1
    assert plan.archived is False
    assert plan.visibility == 'public'
    assert plan.feature_limits == {'projects': 3}

    updated = await svc.update_plan(plan.id, PlanUpdate(description='Updated starter', price=24.99))
    assert updated is not None
    assert float(updated.price) == 24.99
    assert updated.description == 'Updated starter'
    assert updated.version == 2

    history = await svc.get_plan_history(plan.id)
    assert len(history) == 1
    assert history[0].version == 1
    assert float(history[0].price) == 19.99

    archived = await svc.archive_plan(plan.id)
    assert archived is True
    restored = await svc.restore_plan(plan.id)
    assert restored is True
    plan_after = await svc.get_plan(plan.id)
    assert plan_after.archived is False

    cloned = await svc.clone_plan(plan.id, PlanClone(slug='starter-copy'))
    assert cloned is not None
    assert cloned.slug == 'starter-copy'
    assert cloned.id != plan.id
    assert cloned.archived is False

    compare = await svc.compare_plans(plan.id, cloned.id)
    assert compare is not None
    assert compare['diff']['slug']['left'] == 'starter'
    assert compare['diff']['slug']['right'] == 'starter-copy'

    csv_bytes = b'name,slug,price,billing_cycle,setup_fee,trial_days,active,archived,visibility,feature_limits,user_limit,storage_limit,api_limit,addons,optional_features\n' \
                b'Premium,premium,49.99,monthly,0,7,true,false,public,"{""projects"":10}",10,50,10000,"[""priority""]","[""team""]"\n'
    rows = parse_csv_bytes(csv_bytes)
    result = await svc.import_plans(rows)
    assert result['created'] == 1
    assert result['updated'] == 0
    assert result['errors'] == []

    imported = await svc.repo.get_by_slug('premium')
    assert imported is not None
    assert float(imported.price) == 49.99
    assert imported.feature_limits == {'projects': 10}
