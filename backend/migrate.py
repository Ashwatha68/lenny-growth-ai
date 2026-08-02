"""Database migration helper.

Usage:
    python -m backend.migrate

Runs `alembic upgrade head` against the DATABASE_URL configured in .env.
Works with both Supabase/PostgreSQL and local SQLite.
"""

import asyncio
import sys
import os

# --- Windows asyncio fix: must be set before any async work ---
# The default ProactorEventLoop on Windows causes WinError 121 (semaphore timeout)
# with asyncpg. WindowsSelectorEventLoopPolicy is the correct loop for asyncpg on Windows.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Ensure the project root is on the path when run as a module
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from alembic.config import Config
from alembic import command
from backend.config import get_db_url


def run_migrations():
    """Run all pending Alembic migrations."""
    db_url = get_db_url()

    if db_url.startswith("postgresql"):
        provider = "Supabase/PostgreSQL"
    else:
        provider = "Local SQLite"

    print(f"\n[*] Lenny Growth AI -- Database Migrator")
    print(f"    Provider : {provider}")
    print(f"    URL      : {db_url[:60]}..." if len(db_url) > 60 else f"    URL      : {db_url}")
    print()

    # Build Alembic config pointing to our alembic.ini
    alembic_ini_path = os.path.abspath(
        os.path.join(os.path.dirname(__file__), "..", "alembic.ini")
    )

    alembic_cfg = Config(alembic_ini_path)
    # Escape % → %% because Alembic uses ConfigParser which treats % as an interpolation character
    alembic_cfg.set_main_option("sqlalchemy.url", db_url.replace("%", "%%"))

    try:
        print(">> Running migrations (alembic upgrade head)...")
        command.upgrade(alembic_cfg, "head")
        print("[OK] All migrations applied successfully!")
        print()
        print("[+] Tables now ready:")
        print("    - sessions          (conversations)")
        print("    - messages          (chat messages + sources JSON)")
        print("    - artifacts         (generated HTML/Markdown artifacts)")
        print("    - transcript_chunks (RAG podcast search index)")
    except Exception as e:
        print(f"\n[ERROR] Migration failed: {e}")
        sys.exit(1)


if __name__ == "__main__":
    run_migrations()
