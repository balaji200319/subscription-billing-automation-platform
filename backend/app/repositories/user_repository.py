from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from app.models import User
from app.core.security import get_password_hash
import uuid

class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_email(self, email: str) -> Optional[User]:
        q = select(User).where(User.email == email)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def get_by_id(self, user_id: str) -> Optional[User]:
        normalized_id = user_id
        if isinstance(user_id, str):
            try:
                normalized_id = uuid.UUID(user_id)
            except ValueError:
                normalized_id = user_id
        q = select(User).where(User.id == normalized_id)
        res = await self.session.execute(q)
        return res.scalars().first()

    async def create(self, email: str, password: str, **kwargs) -> User:
        hashed = get_password_hash(password)
        user = User(email=email, hashed_password=hashed, **kwargs)
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def set_two_factor(self, user: User, secret: str, enabled: bool = True) -> User:
        user.two_factor_secret = secret
        user.two_factor_enabled = enabled
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def disable_two_factor(self, user: User) -> User:
        user.two_factor_enabled = False
        user.two_factor_secret = None
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user
