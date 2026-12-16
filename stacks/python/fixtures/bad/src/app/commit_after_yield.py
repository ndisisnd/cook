# expect: pattern commit-after-yield
from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

maker: async_sessionmaker[AsyncSession] = async_sessionmaker(expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with maker() as session:
        yield session
        await session.commit()
