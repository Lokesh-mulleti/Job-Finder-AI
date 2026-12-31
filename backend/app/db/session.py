from collections.abc import AsyncGenerator
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
import redis.asyncio as aioredis
from app.core.config import settings
from app.core.logging import logger

# Create asynchronous SQLAlchemy engine
engine = create_async_engine(
    settings.DATABASE_URL or "",
    echo=False,
    future=True,
    pool_size=10,
    max_overflow=20,
    pool_recycle=1800,
    pool_pre_ping=True,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    autocommit=False,
    autoflush=False,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency yielding an isolated database session per request.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def check_database_connection() -> tuple[bool, str]:
    """
    Executes a lightweight query (SELECT 1) to verify database connectivity.
    """
    try:
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
        return True, "connected"
    except Exception as exc:
        logger.error(f"Database health check failed: {str(exc)}")
        return False, str(exc)


async def check_redis_connection() -> tuple[bool, str]:
    """
    Pings the Redis server to verify broker & cache connectivity.
    """
    try:
        redis_client = aioredis.from_url(
            settings.REDIS_URL,
            socket_timeout=3,
            socket_connect_timeout=3,
        )
        await redis_client.ping()
        await redis_client.aclose()  # type: ignore[attr-defined]
        return True, "connected"
    except Exception as exc:
        logger.error(f"Redis health check failed: {str(exc)}")
        return False, str(exc)
