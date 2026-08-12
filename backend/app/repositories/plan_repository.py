from typing import Optional, List, Tuple, Dict, Any
from datetime import datetime
import uuid
from sqlalchemy import select, desc, asc, and_, or_, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Plan, PlanVersion, PlanFeature, PlanAddon, PlanAuditLog
from sqlalchemy.exc import IntegrityError
import json

class PlanRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create(self, **data) -> Plan:
        p = Plan(**data)
        self.session.add(p)
        await self.session.commit()
        await self.session.refresh(p)
        return p

    async def get_by_id(self, plan_id: str) -> Optional[Plan]:
        q = select(Plan).where(Plan.id == plan_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def get_by_slug(self, slug: str) -> Optional[Plan]:
        q = select(Plan).where(func.lower(Plan.slug) == slug.lower())
        res = await self.session.execute(q)
        return res.scalars().first()

    async def update(self, plan: Plan, **data) -> Plan:
        for k, v in data.items():
           if v is not None:
               setattr(plan, k, v)
        plan.updated_at = datetime.utcnow()
        self.session.add(plan)
        await self.session.commit()
        await self.session.refresh(plan)
        return plan

    async def delete(self, plan: Plan) -> None:
        await self.session.delete(plan)
        await self.session.commit()

    async def archive(self, plan: Plan) -> Plan:
        plan.archived = True
        self.session.add(plan)
        await self.session.commit()
        await self.session.refresh(plan)
        return plan

    async def restore(self, plan: Plan) -> Plan:
        plan.archived = False
        self.session.add(plan)
        await self.session.commit()
        await self.session.refresh(plan)
        return plan

    async def add_version_snapshot(self, plan: Plan) -> PlanVersion:
        version = plan.version or 1
        snapshot = PlanVersion(
            plan_id=plan.id,
            version=version,
            name=plan.name,
            slug=plan.slug,
            description=plan.description,
            price=plan.price,
            setup_fee=plan.setup_fee,
            billing_cycle=plan.billing_cycle,
            trial_days=plan.trial_days,
            active=plan.active,
            archived=plan.archived,
            visibility=plan.visibility,
            feature_limits=plan.feature_limits,
            user_limit=plan.user_limit,
            storage_limit=plan.storage_limit,
            api_limit=plan.api_limit,
            api_usage_price=plan.api_usage_price,
            storage_usage_price=plan.storage_usage_price,
            email_usage_price=plan.email_usage_price,
            sms_usage_price=plan.sms_usage_price,
            active_user_price=plan.active_user_price,
            seat_price=plan.seat_price,
            addons=plan.addons,
            optional_features=plan.optional_features,
        )
        self.session.add(snapshot)
        await self.session.commit()
        await self.session.refresh(snapshot)
        return snapshot

    async def add_version(self, plan: Plan) -> PlanVersion:
       snapshot = await self.add_version_snapshot(plan)
       plan.version = (plan.version or 1) + 1
       self.session.add(plan)
       await self.session.commit()
       await self.session.refresh(plan)
       return snapshot

    async def set_features(self, plan: Plan, features: List[Dict[str, Any]]):
       # replace existing features with provided list
       q = select(PlanFeature).where(PlanFeature.plan_id == plan.id)
       res = await self.session.execute(q)
       existing = res.scalars().all()
       for old in existing:
           await self.session.delete(old)
       await self.session.flush()
       for feature in features or []:
           if isinstance(feature, str):
               feature_data = {'name': feature}
           else:
               feature_data = feature or {}
           self.session.add(PlanFeature(
               plan_id=plan.id,
               key=feature_data.get('key') or feature_data.get('name', ''),
               name=feature_data.get('name', ''),
               description=feature_data.get('description'),
               limit=feature_data.get('limit'),
               unit=feature_data.get('unit'),
           ))
       await self.session.commit()
       await self.session.refresh(plan)
       return await self.session.execute(select(PlanFeature).where(PlanFeature.plan_id == plan.id))

    async def set_addons(self, plan: Plan, addons: List[Dict[str, Any]]):
       q = select(PlanAddon).where(PlanAddon.plan_id == plan.id)
       res = await self.session.execute(q)
       existing = res.scalars().all()
       for old in existing:
           await self.session.delete(old)
       await self.session.flush()
       for addon in addons or []:
           if isinstance(addon, str):
               addon_data = {'name': addon}
           else:
               addon_data = addon or {}
           self.session.add(PlanAddon(
               plan_id=plan.id,
               code=addon_data.get('code') or addon_data.get('name', ''),
               name=addon_data.get('name', ''),
               price=addon_data.get('price', 0),
               description=addon_data.get('description'),
           ))
       await self.session.commit()
       await self.session.refresh(plan)
       return await self.session.execute(select(PlanAddon).where(PlanAddon.plan_id == plan.id))

    async def clone(self, plan: Plan, overrides: Dict[str, Any]) -> Plan:
        clone_data = {
            'name': overrides.get('name') or f"{plan.name} Copy",
            'slug': overrides.get('slug') or f"{plan.slug}-copy",
            'description': plan.description,
            'price': plan.price,
            'setup_fee': plan.setup_fee,
            'billing_cycle': plan.billing_cycle,
            'trial_days': plan.trial_days,
            'active': overrides.get('active', plan.active),
            'archived': False,
            'visibility': plan.visibility,
            'feature_limits': plan.feature_limits,
            'user_limit': plan.user_limit,
            'storage_limit': plan.storage_limit,
            'api_limit': plan.api_limit,
            'api_usage_price': plan.api_usage_price,
            'storage_usage_price': plan.storage_usage_price,
            'email_usage_price': plan.email_usage_price,
            'sms_usage_price': plan.sms_usage_price,
            'active_user_price': plan.active_user_price,
            'seat_price': plan.seat_price,
            'addons': plan.addons,
            'optional_features': plan.optional_features,
        }
        # ensure unique slug
        base_slug = clone_data['slug']
        suffix = 1
        while await self.get_by_slug(clone_data['slug']):
            clone_data['slug'] = f"{base_slug}-{suffix}"
            suffix += 1
        cloned = Plan(**clone_data)
        self.session.add(cloned)
        await self.session.commit()
        await self.session.refresh(cloned)
        feature_result = await self.session.execute(select(PlanFeature).where(PlanFeature.plan_id == plan.id))
        features = feature_result.scalars().all()
        addon_result = await self.session.execute(select(PlanAddon).where(PlanAddon.plan_id == plan.id))
        addons = addon_result.scalars().all()
        # clone features and addons from original plan
        await self.set_features(cloned, [
           {
               'key': feature.key,
               'name': feature.name,
               'description': feature.description,
               'limit': feature.limit,
               'unit': feature.unit,
           }
           for feature in features
        ])
        await self.set_addons(cloned, [
           {
               'code': addon.code,
               'name': addon.name,
               'price': float(addon.price or 0),
               'description': addon.description,
           }
           for addon in addons
        ])
        return cloned

    async def get_versions(self, plan_id: str) -> List[PlanVersion]:
        q = select(PlanVersion).where(PlanVersion.plan_id == plan_id).order_by(desc(PlanVersion.version))
        res = await self.session.execute(q)
        return res.scalars().all()

    async def list(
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
    ) -> Tuple[List[Plan], int]:
        q = select(Plan)
        filters = []
        if search:
            like = f"%{search}%"
            filters.append(or_(Plan.name.ilike(like), Plan.slug.ilike(like), Plan.description.ilike(like)))
        if active is not None:
            filters.append(Plan.active == active)
        if archived is not None:
            filters.append(Plan.archived == archived)
        if visibility:
            filters.append(func.lower(Plan.visibility) == visibility.lower())
        if billing_cycle:
            filters.append(func.lower(Plan.billing_cycle) == billing_cycle.lower())
        if min_price is not None:
            filters.append(Plan.price >= min_price)
        if max_price is not None:
            filters.append(Plan.price <= max_price)
        if filters:
            q = q.where(and_(*filters))
        total_q = select(func.count()).select_from(q.subquery())
        col = getattr(Plan, sort_by, None) or Plan.created_at
        if sort_order == 'asc':
            q = q.order_by(asc(col))
        else:
            q = q.order_by(desc(col))
        offset = (page - 1) * size
        q = q.offset(offset).limit(size)
        res = await self.session.execute(q)
        items = res.scalars().all()
        total_res = await self.session.execute(total_q)
        total = total_res.scalar_one()
        return items, int(total)

    def _coerce_uuid(self, value: Optional[str]) -> Optional[uuid.UUID]:
        if value is None or isinstance(value, uuid.UUID):
            return value
        if isinstance(value, str):
            try:
                return uuid.UUID(value)
            except ValueError:
                return None
        return None

    async def add_audit_log(self, actor_id: Optional[str], action: str, resource: str, detail: str = ''):
        # resource is expected to be the plan id for plan audit logs
        log = PlanAuditLog(
            plan_id=self._coerce_uuid(resource),
            actor_id=self._coerce_uuid(actor_id),
            action=action,
            detail=detail,
        )
        self.session.add(log)
        await self.session.commit()
        await self.session.refresh(log)
        return log

    async def bulk_import_from_csv(self, rows: List[Dict[str, str]]) -> Dict[str, Any]:
        created = 0
        updated = 0
        errors: List[str] = []

        def parse_bool(value: Optional[str], default: bool = False) -> bool:
            if value is None:
                return default
            lowered = str(value).strip().lower()
            return lowered in ('1', 'true', 'yes', 'y', 'on')

        def parse_int(value: Optional[str]) -> Optional[int]:
            if value is None or value == '':
                return None
            try:
                return int(float(value))
            except Exception:
                return None

        def parse_float(value: Optional[str], default: float = 0.0) -> float:
            if value is None or value == '':
                return default
            try:
                return float(value)
            except Exception:
                return default

        def parse_json_field(value: Optional[str], default: Any):
            if value is None or value == '':
                return default
            if isinstance(value, (dict, list)):
                return value
            try:
                return json.loads(value)
            except Exception:
                return default

        for idx, row in enumerate(rows, start=1):
            try:
                slug = (row.get('slug') or '').strip()
                if not slug:
                    raise ValueError('slug required')
                existing = await self.get_by_slug(slug)
                data = {
                    'name': row.get('name') if row.get('name') else (existing.name if existing else None),
                    'slug': slug,
                    'description': row.get('description'),
                    'price': parse_float(row.get('price'), 0.0),
                    'setup_fee': parse_float(row.get('setup_fee'), 0.0),
                    'billing_cycle': row.get('billing_cycle') or 'monthly',
                    'trial_days': parse_int(row.get('trial_days')) or 0,
                    'active': parse_bool(row.get('active'), True),
                    'archived': parse_bool(row.get('archived'), False),
                    'visibility': row.get('visibility') or 'public',
                    'feature_limits': parse_json_field(row.get('feature_limits'), {}),
                    'user_limit': parse_int(row.get('user_limit')),
                    'storage_limit': parse_int(row.get('storage_limit')),
                    'api_limit': parse_int(row.get('api_limit')),
                            'api_usage_price': parse_float(row.get('api_usage_price'), 0.0),
                            'storage_usage_price': parse_float(row.get('storage_usage_price'), 0.0),
                            'email_usage_price': parse_float(row.get('email_usage_price'), 0.0),
                            'sms_usage_price': parse_float(row.get('sms_usage_price'), 0.0),
                            'active_user_price': parse_float(row.get('active_user_price'), 0.0),
                            'seat_price': parse_float(row.get('seat_price'), 0.0),
                            'addons': parse_json_field(row.get('addons'), []),
                            'optional_features': parse_json_field(row.get('optional_features'), []),
                }
                if existing:
                    await self.update(existing, **data)
                    updated += 1
                else:
                    await self.create(**data)
                    created += 1
            except Exception as exc:
                errors.append(f'row {idx}: {str(exc)}')
        return {'created': created, 'updated': updated, 'errors': errors}
