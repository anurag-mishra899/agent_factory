"""SQLite database setup with async SQLAlchemy."""

from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy import event
from typing import AsyncGenerator

from .config import get_settings


class Base(DeclarativeBase):
    """Base class for all database models."""
    pass


settings = get_settings()

engine = create_async_engine(
    settings.database_url,
    echo=settings.debug,
    future=True,
)

async_session_maker = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency to get database session."""
    async with async_session_maker() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_db() -> None:
    """Initialize database tables and seed sample data."""
    # Import models to ensure they are registered with Base.metadata
    from .models import tool, agent, audit  # noqa: F401

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    # Seed sample data for demo
    from .seed import seed_database
    async with async_session_maker() as session:
        result = await seed_database(session)
        if result["tools"] > 0 or result["agents"] > 0:
            print(f"Seeded database: {result['tools']} tools, {result['agents']} agents")


async def close_db() -> None:
    """Close database connections."""
    await engine.dispose()
