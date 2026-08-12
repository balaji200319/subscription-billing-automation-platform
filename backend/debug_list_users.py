import asyncio
from app.db.session import async_session
from app.models import User

async def list_users():
    async with async_session() as s:
        res = await s.execute(__import__('sqlalchemy').select(User))
        users = res.scalars().all()
        for u in users:
            print(u.id, u.email, u.created_at)

if __name__ == '__main__':
    asyncio.run(list_users())
