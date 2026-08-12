from app.repositories.plan_repository import PlanRepository
from app.schemas.plan import PlanCreate, PlanUpdate, PlanClone
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Tuple, List, Optional, Dict, Any
from sqlalchemy import select, desc
from app.models import PlanAuditLog

class PlanService:
    def __init__(self, session: AsyncSession):
        self.repo = PlanRepository(session)

    async def create_plan(self, payload: PlanCreate):
        data = payload.dict(exclude={'features', 'addons'})
        plan = await self.repo.create(**data)
        if payload.features:
           await self.repo.set_features(plan, payload.features)
        if payload.addons:
           await self.repo.set_addons(plan, payload.addons)
        await self.repo.add_audit_log(None, action='create_plan', resource=str(plan.id), detail=f'created plan {plan.slug}')
        return plan

    async def get_plan(self, plan_id: str):
        return await self.repo.get_by_id(plan_id)

    async def update_plan(self, plan_id: str, payload: PlanUpdate):
        plan = await self.repo.get_by_id(plan_id)
        if not plan:
           return None
        data = payload.dict(exclude_unset=True)
        features = data.pop('features', None)
        addons = data.pop('addons', None)
        if not data and features is None and addons is None:
           return plan
        if 'slug' in data and data['slug'] and data['slug'] != plan.slug:
           existing = await self.repo.get_by_slug(data['slug'])
           if existing and str(existing.id) != str(plan.id):
               raise ValueError('Slug already in use')
        await self.repo.add_version(plan)
        updated = await self.repo.update(plan, **data)
        if features is not None:
           await self.repo.set_features(updated, features)
        if addons is not None:
           await self.repo.set_addons(updated, addons)
        await self.repo.add_audit_log(None, action='update_plan', resource=str(plan.id), detail=f'updated fields: {", ".join(list(data.keys()) + (["features"] if features is not None else []) + (["addons"] if addons is not None else []))}')
        return updated

    async def delete_plan(self, plan_id: str):
        plan = await self.repo.get_by_id(plan_id)
        if not plan:
            return False
        await self.repo.delete(plan)
        await self.repo.add_audit_log(None, action='delete_plan', resource=str(plan.id), detail='deleted plan')
        return True

    async def archive_plan(self, plan_id: str):
        plan = await self.repo.get_by_id(plan_id)
        if not plan:
            return False
        await self.repo.archive(plan)
        await self.repo.add_audit_log(None, action='archive_plan', resource=str(plan.id), detail='archived plan')
        return True

    async def restore_plan(self, plan_id: str):
        plan = await self.repo.get_by_id(plan_id)
        if not plan:
            return False
        await self.repo.restore(plan)
        await self.repo.add_audit_log(None, action='restore_plan', resource=str(plan.id), detail='restored plan')
        return True

    async def clone_plan(self, plan_id: str, payload: PlanClone):
        plan = await self.repo.get_by_id(plan_id)
        if not plan:
           return None
        clone_data = payload.dict(exclude_unset=True)
        cloned = await self.repo.clone(plan, clone_data)
        await self.repo.add_audit_log(None, action='clone_plan', resource=str(cloned.id), detail=f'cloned from {plan.id}')
        return cloned

    async def list_plans(
        self,
        page: int = 1,
        size: int = 10,
        search: Optional[str] = None,
        active: Optional[bool] = None,
        archived: Optional[bool] = None,
        visibility: Optional[str] = None,
        billing_cycle: Optional[str] = None,
        min_price: Optional[float] = None,
        max_price: Optional[float] = None,
        sort_by: str = 'created_at',
        sort_order: str = 'desc',
    ) -> Tuple[List, int]:
        return await self.repo.list(
            page=page,
            size=size,
            search=search,
            active=active,
            archived=archived,
            visibility=visibility,
            billing_cycle=billing_cycle,
            min_price=min_price,
            max_price=max_price,
            sort_by=sort_by,
            sort_order=sort_order,
        )

    async def get_plan_history(self, plan_id: str):
        return await self.repo.get_versions(plan_id)

    async def compare_plans(self, left_id: str, right_id: str) -> Optional[Dict[str, Any]]:
        left = await self.repo.get_by_id(left_id)
        right = await self.repo.get_by_id(right_id)
        if not left or not right:
            return None
        fields = [
            'name', 'slug', 'description', 'price', 'setup_fee', 'billing_cycle', 'trial_days',
            'active', 'archived', 'visibility', 'feature_limits', 'user_limit', 'storage_limit',
            'api_limit', 'addons', 'optional_features',
        ]
        def serialize(plan):
            return {field: getattr(plan, field) for field in fields}
        diff = {}
        for field in fields:
            left_value = getattr(left, field)
            right_value = getattr(right, field)
            if left_value != right_value:
                diff[field] = {'left': left_value, 'right': right_value}
        return {'left': serialize(left), 'right': serialize(right), 'diff': diff}

    async def get_plan_audit_logs(self, plan_id: str):
        q = select(PlanAuditLog).where(PlanAuditLog.plan_id == plan_id).order_by(desc(PlanAuditLog.created_at))
        res = await self.repo.session.execute(q)
        return res.scalars().all()

    async def import_plans(self, rows: List[Dict[str, Any]]):
        return await self.repo.bulk_import_from_csv(rows)
