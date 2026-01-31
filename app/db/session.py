from typing import AsyncGenerator

from app.core.setting import settings
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

_echo = settings.ENV_SETTING.value != "production"
_engine_kw: dict = {"echo": _echo}
if "sqlite" not in settings.DB_DSN:
    _engine_kw["pool_size"] = 10
    _engine_kw["max_overflow"] = 20
engine = create_async_engine(settings.DB_DSN, **_engine_kw)

AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()
