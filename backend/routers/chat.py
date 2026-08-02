import json
import asyncio
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from pydantic import BaseModel
from typing import Optional, List
from backend.database import AsyncSessionLocal
from backend.models import SessionModel, MessageModel, ArtifactModel
from backend.agents.router import AgentRouter
from backend.agents.skills.artifact_generator import extract_artifact_from_text

router = APIRouter(prefix="/api/chat", tags=["chat"])

class ChatStreamRequest(BaseModel):
    session_id: str
    message: str
    llm_provider: Optional[str] = "ollama"
    model_name: Optional[str] = "llama3:latest"
    skill_mode: Optional[str] = "auto"

@router.post("/stream")
async def chat_stream_endpoint(req: ChatStreamRequest):
    session_id = req.session_id
    user_query = req.message

    async with AsyncSessionLocal() as db:
        session_res = await db.execute(select(SessionModel).where(SessionModel.id == session_id))
        session_obj = session_res.scalar_one_or_none()
        if not session_obj:
            # Create session on the fly if not exists
            session_obj = SessionModel(
                id=session_id,
                title=user_query[:35] + "..." if len(user_query) > 35 else user_query,
                active_llm=req.llm_provider or "ollama",
                model_name=req.model_name or "llama3:latest",
                skill_mode=req.skill_mode or "auto"
            )
            db.add(session_obj)
            await db.commit()
        else:
            # Update session info
            session_obj.active_llm = req.llm_provider or session_obj.active_llm
            session_obj.model_name = req.model_name or session_obj.model_name
            session_obj.skill_mode = req.skill_mode or session_obj.skill_mode
            if session_obj.title == "New Chat":
                session_obj.title = user_query[:35] + "..." if len(user_query) > 35 else user_query
            await db.commit()

        # Load message history
        msg_res = await db.execute(
            select(MessageModel).where(MessageModel.session_id == session_id).order_by(MessageModel.created_at.asc())
        )
        existing_msgs = msg_res.scalars().all()
        chat_history = [{"role": m.role, "content": m.content} for m in existing_msgs[-8:]]

        # Save user message to DB
        user_msg_obj = MessageModel(
            session_id=session_id,
            role="user",
            content=user_query
        )
        db.add(user_msg_obj)
        await db.commit()

    async def event_generator():
        stream_gen, sources, resolved_mode = await AgentRouter.process_chat(
            query=user_query,
            chat_history=chat_history,
            provider=req.llm_provider,
            model_name=req.model_name,
            skill_mode=req.skill_mode
        )

        # Yield metadata event (sources & skill mode)
        meta_event = {
            "type": "metadata",
            "skill_mode": resolved_mode,
            "sources": sources
        }
        yield f"data: {json.dumps(meta_event)}\n\n"

        full_assistant_response = ""

        async for token in stream_gen:
            full_assistant_response += token
            token_event = {"type": "token", "content": token}
            yield f"data: {json.dumps(token_event)}\n\n"

        # Check for generated artifact in response
        artifact_data = extract_artifact_from_text(full_assistant_response, mode=resolved_mode)

        async with AsyncSessionLocal() as db:
            # Save assistant response
            assist_msg_obj = MessageModel(
                session_id=session_id,
                role="assistant",
                content=full_assistant_response,
                sources=sources
            )
            db.add(assist_msg_obj)
            await db.commit()
            await db.refresh(assist_msg_obj)

            if artifact_data:
                import uuid
                art_obj = ArtifactModel(
                    id=str(uuid.uuid4()),
                    session_id=session_id,
                    message_id=assist_msg_obj.id,
                    type=artifact_data.get("type", "markdown"),
                    title=artifact_data.get("title", "Untitled Artifact"),
                    content=artifact_data.get("content", "")
                )
                db.add(art_obj)
                await db.commit()

                art_event = {
                    "type": "artifact",
                    "artifact": {
                        "id": art_obj.id,
                        "session_id": art_obj.session_id,
                        "message_id": art_obj.message_id,
                        "type": art_obj.type,
                        "title": art_obj.title,
                        "content": art_obj.content
                    }
                }
                yield f"data: {json.dumps(art_event)}\n\n"

        yield "data: {\"type\": \"done\"}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
