from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.session import async_session
from app.repositories.user_repository import UserRepository
from app.core.security import create_access_token, create_refresh_token
from app.models import Role, UserRole, RefreshToken
from datetime import datetime, timedelta
from sqlalchemy import select

router = APIRouter(prefix="/api/v1/setup", tags=["setup"])

async def get_db():
    async with async_session() as session:
        yield session

@router.post('/seed-admin')
async def seed_admin(email: str, password: str, session: AsyncSession = Depends(get_db)):
    """Create an admin role and a user assigned to it. Returns access and refresh tokens.

    This endpoint is intended for test/bootstrap only and should be removed or protected in production.
    """
    # create or get role
    q = select(Role).where(Role.name == 'admin')
    res = await session.execute(q)
    role = res.scalars().first()
    if not role:
        role = Role(name='admin', description='Administrator')
        session.add(role)
        await session.commit()
        await session.refresh(role)

    repo = UserRepository(session)
    existing = await repo.get_by_email(email)
    if existing:
        user = existing
    else:
        user = await repo.create(email=email, password=password)
    # assign role if not assigned
    q = select(UserRole).where(UserRole.user_id == user.id, UserRole.role_id == role.id)
    res = await session.execute(q)
    ur = res.scalars().first()
    if not ur:
        ur = UserRole(user_id=user.id, role_id=role.id)
        session.add(ur)
        await session.commit()
    # create tokens
    access = create_access_token(str(user.id))
    refresh = create_refresh_token(str(user.id))
    rt = RefreshToken(user_id=user.id, token=refresh, created_at=datetime.utcnow(), expires_at=datetime.utcnow()+timedelta(days=30))
    session.add(rt)
    await session.commit()
    return {"access_token": access, "refresh_token": refresh, "token_type": "bearer", "user": {"id": str(user.id), "email": user.email}}
