from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from pydantic import BaseModel
from typing import List, Optional
from backend.database import get_db
from backend.models import SessionModel, MessageModel, ArtifactModel

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

class CreateSessionRequest(BaseModel):
    title: Optional[str] = "New Chat"
    active_llm: Optional[str] = "ollama"
    model_name: Optional[str] = "llama3:latest"
    skill_mode: Optional[str] = "auto"

class SessionResponse(BaseModel):
    id: str
    title: str
    active_llm: str
    model_name: str
    skill_mode: str
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True

class MessageResponse(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    sources: Optional[list] = []
    created_at: str

class ArtifactResponse(BaseModel):
    id: str
    session_id: str
    message_id: Optional[str]
    type: str
    title: str
    content: str
    created_at: str

class SessionDetailResponse(SessionResponse):
    messages: List[MessageResponse] = []
    artifacts: List[ArtifactResponse] = []

@router.get("", response_model=List[SessionResponse])
async def list_sessions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(SessionModel).order_by(SessionModel.updated_at.desc()))
    sessions = result.scalars().all()
    return [
        SessionResponse(
            id=s.id,
            title=s.title,
            active_llm=s.active_llm,
            model_name=s.model_name,
            skill_mode=s.skill_mode,
            created_at=s.created_at.isoformat() if s.created_at else "",
            updated_at=s.updated_at.isoformat() if s.updated_at else ""
        )
        for s in sessions
    ]

@router.post("", response_model=SessionResponse)
async def create_session(req: CreateSessionRequest, db: AsyncSession = Depends(get_db)):
    new_session = SessionModel(
        title=req.title or "New Chat",
        active_llm=req.active_llm or "ollama",
        model_name=req.model_name or "llama3:latest",
        skill_mode=req.skill_mode or "auto"
    )
    db.add(new_session)
    await db.commit()
    await db.refresh(new_session)
    return SessionResponse(
        id=new_session.id,
        title=new_session.title,
        active_llm=new_session.active_llm,
        model_name=new_session.model_name,
        skill_mode=new_session.skill_mode,
        created_at=new_session.created_at.isoformat() if new_session.created_at else "",
        updated_at=new_session.updated_at.isoformat() if new_session.updated_at else ""
    )

@router.get("/{session_id}", response_model=SessionDetailResponse)
async def get_session(session_id: str, db: AsyncSession = Depends(get_db)):
    session_result = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    messages_result = await db.execute(
        select(MessageModel).where(MessageModel.session_id == session_id).order_by(MessageModel.created_at.asc())
    )
    messages = messages_result.scalars().all()

    artifacts_result = await db.execute(
        select(ArtifactModel).where(ArtifactModel.session_id == session_id).order_by(ArtifactModel.created_at.desc())
    )
    artifacts = artifacts_result.scalars().all()

    return SessionDetailResponse(
        id=session.id,
        title=session.title,
        active_llm=session.active_llm,
        model_name=session.model_name,
        skill_mode=session.skill_mode,
        created_at=session.created_at.isoformat() if session.created_at else "",
        updated_at=session.updated_at.isoformat() if session.updated_at else "",
        messages=[
            MessageResponse(
                id=m.id,
                session_id=m.session_id,
                role=m.role,
                content=m.content,
                sources=m.sources or [],
                created_at=m.created_at.isoformat() if m.created_at else ""
            )
            for m in messages
        ],
        artifacts=[
            ArtifactResponse(
                id=a.id,
                session_id=a.session_id,
                message_id=a.message_id,
                type=a.type,
                title=a.title,
                content=a.content,
                created_at=a.created_at.isoformat() if a.created_at else ""
            )
            for a in artifacts
        ]
    )

@router.delete("/{session_id}")
async def delete_session(session_id: str, db: AsyncSession = Depends(get_db)):
    session_result = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
    session = session_result.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    await db.delete(session)
    await db.commit()
    return {"status": "deleted", "id": session_id}
