from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from pydantic import BaseModel
from typing import List, Optional
from backend.database import get_db
from backend.models import ArtifactModel

router = APIRouter(prefix="/api/artifacts", tags=["artifacts"])

class ArtifactSchema(BaseModel):
    id: str
    session_id: str
    message_id: Optional[str]
    type: str
    title: str
    content: str
    created_at: str

@router.get("/session/{session_id}", response_model=List[ArtifactSchema])
async def get_artifacts_by_session(session_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(ArtifactModel).where(ArtifactModel.session_id == session_id).order_by(ArtifactModel.created_at.desc())
    )
    artifacts = result.scalars().all()
    return [
        ArtifactSchema(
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

@router.get("/{artifact_id}", response_model=ArtifactSchema)
async def get_artifact(artifact_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(ArtifactModel).where(ArtifactModel.id == artifact_id))
    artifact = result.scalar_one_or_none()
    if not artifact:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return ArtifactSchema(
        id=artifact.id,
        session_id=artifact.session_id,
        message_id=artifact.message_id,
        type=artifact.type,
        title=artifact.title,
        content=artifact.content,
        created_at=artifact.created_at.isoformat() if artifact.created_at else ""
    )
