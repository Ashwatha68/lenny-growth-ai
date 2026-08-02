from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from backend.config import get_db_url

DATABASE_URL = get_db_url()

_is_postgres = DATABASE_URL.startswith("postgresql")

# PostgreSQL: connection pooling + ssl='require' (encrypts but skips cert verification).
# Supabase's shared pooler uses a self-signed cert chain, so create_default_context() fails.
if _is_postgres:
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        future=True,
        pool_size=5,
        max_overflow=10,
        pool_pre_ping=True,
        pool_recycle=300,
        connect_args={"ssl": "require"},
    )
else:
    engine = create_async_engine(
        DATABASE_URL,
        echo=False,
        future=True,
        connect_args={"check_same_thread": False},
    )

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

async def get_db():
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    """Create tables if they don't exist (used as a safety net; Alembic handles migrations)."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
