import asyncio
import os
import json
from backend.database import init_db
from backend.rag.retriever import retrieve_transcript_chunks
from backend.agents.router import AgentRouter

async def test_backend_pipeline():
    print("=== Testing FastAPI & RAG Search Pipeline ===")
    await init_db()

    # 1. Test Retrieval for Brian Chesky query
    query = "What is Brian Chesky's product management strategy at Airbnb?"
    print(f"\n[Search Test] Query: '{query}'")
    chunks = retrieve_transcript_chunks(query, top_k=3)
    print(f"Retrieved {len(chunks)} chunks.")
    for idx, c in enumerate(chunks, 1):
        print(f" Chunk {idx}: Guest='{c['guest']}', Title='{c['title']}', Score={c['score']}")

    # 2. Test Skill Mode Detection
    print("\n[Intent Router Test]")
    m1 = AgentRouter.detect_skill_mode("How does Airbnb handle product management?")
    m2 = AgentRouter.detect_skill_mode("Write a Ship30for30 essay on PLG growth loops")
    m3 = AgentRouter.detect_skill_mode("Generate an HTML growth calculator widget")

    print(f" Mode 1: {m1} (Expected: qa)")
    print(f" Mode 2: {m2} (Expected: ship30)")
    print(f" Mode 3: {m3} (Expected: artifact)")

    assert m1 == "qa"
    assert m2 == "ship30"
    assert m3 == "artifact"

    # 3. Test LLMFactory fallback output for Ship30 mode
    print("\n[LLMFactory Fallback Test]")
    from backend.agents.llm_factory import LLMFactory
    gen, sources, mode = await AgentRouter.process_chat("Write an atomic essay on PLG growth loops", [], skill_mode="ship30")
    response_tokens = []
    async for token in gen:
        response_tokens.append(token)
    full_resp = "".join(response_tokens)
    print(f" Response length: {len(full_resp)} chars")
    assert "Ship30 Atomic Essay" in full_resp
    assert "<artifact" in full_resp
    print(" [SUCCESS] Ship30 essay returned correct Markdown Artifact response!")

    print("\n[SUCCESS] All Backend Core Verification Tests Passed Successfully!")

if __name__ == "__main__":
    asyncio.run(test_backend_pipeline())
