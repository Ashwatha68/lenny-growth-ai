"""Alembic async migration environment.

Reads DATABASE_URL from .env (via backend.config) and runs migrations
using asyncpg for PostgreSQL or aiosqlite for local SQLite dev.

Windows Fix: Uses WindowsSelectorEventLoopPolicy to avoid WinError 121
(semaphore timeout) caused by the default ProactorEventLoop incompatibility
with asyncpg socket operations.
"""

import asyncio
import sys
from logging.config import fileConfig
from alembic import context
from sqlalchemy.ext.asyncio import create_async_engine

# --- Windows asyncio fix (must be set BEFORE any async code runs) ---
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Load Alembic config
config = context.config

# Set up logging from alembic.ini
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import Base metadata from our models (registers all tables)
from backend.models import Base  # noqa: E402
target_metadata = Base.metadata

# Override the sqlalchemy.url from alembic.ini with our runtime DATABASE_URL
from backend.config import get_db_url  # noqa: E402
DB_URL = get_db_url()
# Escape % → %% to prevent ConfigParser interpolation errors (e.g. %5B in URL-encoded passwords)
config.set_main_option("sqlalchemy.url", DB_URL.replace("%", "%%"))

# Build engine kwargs — ssl='require' for Supabase pooler (self-signed cert, encryption only)
_engine_kwargs = {"echo": False, "future": True}
if DB_URL.startswith("postgresql"):
    # 'require' = encrypted but skip cert verification (needed for Supabase shared pooler)
    _engine_kwargs["connect_args"] = {"ssl": "require"}


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode — generates SQL script without a live connection."""
    url = config.get_main_option("sqlalchemy.url")
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online() -> None:
    """Run migrations in 'online' mode — connects to the live database."""
    connectable = create_async_engine(DB_URL, **_engine_kwargs)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
