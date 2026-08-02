import os
import sys
import asyncio

# --- Windows asyncio fix ---
# asyncpg requires WindowsSelectorEventLoopPolicy on Windows.
# The default ProactorEventLoop causes WinError 121 (semaphore timeout) when
# connecting to remote PostgreSQL (Supabase) via asyncpg.
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.config import settings
from backend.database import init_db
from backend.routers import sessions, artifacts, settings as settings_router, chat, ingest

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup DB initialization
    print(f"[Main] Initializing Database ({settings.DEFAULT_LLM_PROVIDER})...")
    await init_db()

    # Check if Supabase database transcript_chunks table has rows
    try:
        from backend.database import AsyncSessionLocal
        from backend.models import TranscriptChunkModel
        from sqlalchemy.future import select
        from backend.rag.ingest import run_ingestion

        async with AsyncSessionLocal() as db:
            res = await db.execute(select(TranscriptChunkModel.id).limit(1))
            has_chunks = res.scalar_one_or_none() is not None
            if not has_chunks:
                print("[Main] Supabase database 'transcript_chunks' table is empty. Starting automatic background ingestion into Supabase...")
                asyncio.create_task(run_ingestion())
            else:
                print("[Main] Supabase database 'transcript_chunks' table verified with active indexed transcript chunks.")
    except Exception as e:
        print(f"[Main] Error checking transcript_chunks table: {e}")

    yield
    print("[Main] Server shutting down...")

app = FastAPI(
    title=settings.APP_NAME,
    description="Conversational Assistant & Content Generator over Lenny's Podcast Transcripts",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for local dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(sessions.router)
app.include_router(artifacts.router)
app.include_router(settings_router.router)
app.include_router(chat.router)
app.include_router(ingest.router)

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "default_llm": settings.DEFAULT_LLM_PROVIDER,
        "ollama_model": settings.OLLAMA_MODEL
    }
