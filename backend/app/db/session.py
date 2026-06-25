"""Database session configuration and dependency injection helper."""

from collections.abc import AsyncGenerator
import structlog
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import get_settings

logger = structlog.get_logger(__name__)
settings = get_settings()

# Create async engine. Use a pool of size 5-20 depending on requirements.
# Echo SQL commands only in development if debug is enabled.
engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
)

# Async session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Dependency generator for async database sessions.
    Automatically handles rollback on exceptions and ensures session closure.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception as e:
            logger.error("Database session exception occurred. Transaction rolled back.", error=str(e))
            await session.rollback()
            raise
        finally:
            await session.close()
