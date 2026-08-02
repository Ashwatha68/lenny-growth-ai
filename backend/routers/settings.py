import httpx
from fastapi import APIRouter
from pydantic import BaseModel
from typing import Optional, List
from backend.config import settings

router = APIRouter(prefix="/api/settings", tags=["settings"])

class SettingsResponse(BaseModel):
    default_llm_provider: str
    ollama_base_url: str
    ollama_model: str
    claude_available: bool
    openai_available: bool

class UpdateSettingsRequest(BaseModel):
    llm_provider: Optional[str] = None
    ollama_model: Optional[str] = None

@router.get("", response_model=SettingsResponse)
async def get_settings():
    return SettingsResponse(
        default_llm_provider=settings.DEFAULT_LLM_PROVIDER,
        ollama_base_url=settings.OLLAMA_BASE_URL,
        ollama_model=settings.OLLAMA_MODEL,
        claude_available=bool(settings.ANTHROPIC_API_KEY and settings.ANTHROPIC_API_KEY.strip()),
        openai_available=bool(settings.OPENAI_API_KEY and settings.OPENAI_API_KEY.strip())
    )

@router.post("")
async def update_settings(req: UpdateSettingsRequest):
    if req.llm_provider:
        settings.DEFAULT_LLM_PROVIDER = req.llm_provider
    if req.ollama_model:
        settings.OLLAMA_MODEL = req.ollama_model
    return {"status": "updated", "provider": settings.DEFAULT_LLM_PROVIDER, "model": settings.OLLAMA_MODEL}

@router.get("/ollama/models")
async def list_ollama_models():
    """Fetch locally available models installed in Ollama."""
    try:
        async with httpx.AsyncClient(timeout=3.0) as client:
            resp = await client.get(f"{settings.OLLAMA_BASE_URL}/api/tags")
            if resp.status_code == 200:
                data = resp.json()
                models = [m.get("name") for m in data.get("models", [])]
                return {"online": True, "models": models}
    except Exception as e:
        pass
    return {"online": False, "models": ["llama3:latest", "mistral", "qwen2.5"]}
