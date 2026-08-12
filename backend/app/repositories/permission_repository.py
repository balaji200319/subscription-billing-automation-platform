from typing import Optional, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import Permission, Role
from app.models_extras import RolePermission

class PermissionRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_permission(self, name: str) -> Optional[Permission]:
        q = select(Permission).where(Permission.name == name)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def create_permission(self, name: str, description: str = '') -> Permission:
        p = Permission(name=name, description=description)
        self.session.add(p)
        await self.session.commit()
        await self.session.refresh(p)
        return p

    async def assign_permission_to_role(self, role_id: str, permission_id: str):
        rp = RolePermission(role_id=role_id, permission_id=permission_id)
        self.session.add(rp)
        await self.session.commit()
        await self.session.refresh(rp)
        return rp

    async def role_has_permission(self, role_name: str, permission_name: str) -> bool:
        q = select(Role).where(Role.name == role_name)
        res = await self.session.execute(q)
        role = res.scalars().first()
        if not role:
            return False
        q2 = select(Permission).join(RolePermission, Permission.id == RolePermission.permission_id).where(RolePermission.role_id == role.id, Permission.name == permission_name)
        res2 = await self.session.execute(q2)
        perm = res2.scalars().first()
        return perm is not None
