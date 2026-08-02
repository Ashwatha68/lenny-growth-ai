import os
import sys
import socket
from typing import Optional
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    APP_NAME: str = "The Lenny Growth Assistant"
    APP_ENV: str = "development"
    PORT: int = 8000
    
    # LLM Settings
    DEFAULT_LLM_PROVIDER: str = "ollama"  # "ollama", "claude", "openai"
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3:latest"
    
    # Cloud Keys
    ANTHROPIC_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    
    # Database URL: Remote Postgres (Supabase/Railway) or local SQLite fallback
    DATABASE_URL: Optional[str] = None
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"

settings = Settings()


def _force_ipv4_in_url(db_url: str) -> str:
    """
    On Windows, DNS resolution often returns IPv6 addresses for Supabase hostnames.
    asyncpg cannot connect to Supabase over IPv6 (port 5432 is blocked for IPv6).
    This function resolves the hostname to its IPv4 address and substitutes it
    back into the connection URL so asyncpg connects over IPv4 directly.
    """
    if sys.platform != "win32":
        return db_url  # Only needed on Windows

    try:
        from urllib.parse import urlparse
        parsed = urlparse(db_url)
        hostname = parsed.hostname
        port = parsed.port or 5432

        if not hostname:
            return db_url

        # Request only AF_INET (IPv4) addresses
        addr_infos = socket.getaddrinfo(hostname, port, socket.AF_INET, socket.SOCK_STREAM)
        if not addr_infos:
            return db_url

        ipv4_addr = addr_infos[0][4][0]
        print(f"[Config] Resolved {hostname} -> {ipv4_addr} (IPv4 forced for Windows/asyncpg)")

        # Replace @hostname: with @ipv4: in the URL
        # The hostname appears right after @ and before the port colon
        db_url = db_url.replace(f"@{hostname}:", f"@{ipv4_addr}:", 1)
    except Exception as e:
        print(f"[Config] IPv4 resolution failed ({e}), using original hostname")

    return db_url


def get_db_url() -> str:
    """Return the resolved async-compatible database URL."""
    if settings.DATABASE_URL and settings.DATABASE_URL.strip():
        db_url = settings.DATABASE_URL.strip()

        # Convert postgres:// → postgresql+asyncpg://
        if db_url.startswith("postgres://"):
            db_url = db_url.replace("postgres://", "postgresql+asyncpg://", 1)
        elif db_url.startswith("postgresql://"):
            db_url = db_url.replace("postgresql://", "postgresql+asyncpg://", 1)

        # Force IPv4 on Windows to bypass IPv6 connection failures
        db_url = _force_ipv4_in_url(db_url)

        return db_url

    # SQLite local fallback
    db_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "lenny_growth.db"))
    return f"sqlite+aiosqlite:///{db_path}"
