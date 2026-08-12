import asyncio
from app.db.session import engine, Base

async def create():
    print('Creating DB tables...')
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print('Done')

if __name__ == '__main__':
    asyncio.run(create())
