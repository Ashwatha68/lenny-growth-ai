from fastapi import APIRouter, BackgroundTasks
from backend.rag.ingest import run_ingestion, INDEX_CACHE_PATH
import os

router = APIRouter(prefix="/api/ingest", tags=["ingest"])

@router.get("/status")
async def ingest_status():
    indexed = os.path.exists(INDEX_CACHE_PATH)
    chunk_count = 0
    if indexed:
        try:
            import pickle
            with open(INDEX_CACHE_PATH, "rb") as f:
                data = pickle.load(f)
                chunk_count = len(data.get("chunks", []))
        except Exception:
            pass
    return {
        "indexed": indexed,
        "total_chunks": chunk_count,
        "index_path": INDEX_CACHE_PATH
    }

@router.post("/run")
async def trigger_ingest(background_tasks: BackgroundTasks, limit: int = None):
    background_tasks.add_task(run_ingestion, limit)
    return {"status": "started", "message": "Transcript ingestion started in background."}
