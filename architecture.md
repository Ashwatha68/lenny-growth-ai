# Technical Architecture & System Design
## The Lenny Growth Assistant

---

## 1. System Overview & Layer Architecture

The Lenny Growth Assistant architecture is structured into four cleanly decoupled layers:

```
[ FRONTEND LAYER ]  React 18 + TypeScript + Vite + Glassmorphism UI
         |
         | HTTP REST / SSE Stream
         v
[ API LAYER ]       FastAPI (Async Python 3.10) + Pydantic Schema Validation
         |
         +--> [ SESSION & DATA LAYER ]   PostgreSQL (Supabase/Railway) / SQLite
         |
         +--> [ RAG SEARCH RETRIEVER ]  Hybrid BM25 + Vector Semantic Store
         |
         v
[ AGENT ROUTER LAYER ]  Orchestrator -> Skill Handlers (Q&A, Ship30, Artifact)
         |
         v
[ UNIFIED LLM BRIDGE ]  Ollama REST API / Anthropic SDK / OpenAI SDK
```

---

## 2. Database Schema (PostgreSQL / SQLite)

The database schema manages user sessions, persistent messages, generated artifacts, and podcast transcript chunks.

```sql
-- 1. Sessions Table
CREATE TABLE sessions (
    id VARCHAR(36) PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    active_llm VARCHAR(50) NOT NULL DEFAULT 'ollama',
    model_name VARCHAR(100) NOT NULL DEFAULT 'llama3:latest',
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Messages Table
CREATE TABLE messages (
    id VARCHAR(36) PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    role VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content TEXT NOT NULL,
    sources JSONB DEFAULT '[]'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Artifacts Table
CREATE TABLE artifacts (
    id VARCHAR(36) PRIMARY KEY,
    session_id VARCHAR(36) NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    message_id VARCHAR(36) REFERENCES messages(id) ON DELETE CASCADE,
    type VARCHAR(50) NOT NULL CHECK (type IN ('html', 'markdown', 'code')),
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 4. Transcript Chunks Table (RAG Metadata)
CREATE TABLE transcript_chunks (
    id VARCHAR(36) PRIMARY KEY,
    guest VARCHAR(255) NOT NULL,
    title VARCHAR(255) NOT NULL,
    publish_date VARCHAR(20),
    episode_slug VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    chunk_index INTEGER NOT NULL
);
```

---

## 3. RAG Retrieval & Ingestion Architecture

### 3.1 Ingestion Pipeline
1. **Frontmatter Extraction:** Parse Markdown YAML headers from `temp_transcripts/episodes/*/transcript.md` (guest, title, publish_date, youtube_url, keywords).
2. **Semantic Chunking:** Split transcripts by speaker turns (`Lenny (...)`, `Guest (...)`) combined with token-bounded sliding window (500 words per chunk, 50 word overlap).
3. **Dual Vector & Keyword Indexing:**
   - **BM25 Inverted Index:** Optimized for exact keyword hits (e.g. "Brian Chesky product management", "Elena Verna PLG").
   - **Vector Embedding Index:** Dense vector representations for semantic search.

### 3.2 Hybrid Search Algorithm
$$\text{Score}(d, q) = \alpha \cdot \text{BM25}(d, q) + (1 - \alpha) \cdot \text{CosineSimilarity}(e_d, e_q)$$
Where $\alpha = 0.5$, ensuring a perfect balance between precise guest/keyword quotes and conceptual semantic match.

---

## 4. Agentic Routing & Skill Architecture

The Agent Router dynamically evaluates incoming user prompts to determine the optimal execution skill:

```
                  +-----------------------+
                  |  User Prompt Received |
                  +-----------+-----------+
                              |
                              v
                  +-----------------------+
                  |  Agent Intent Router  |
                  +-----------+-----------+
                              |
         +--------------------+--------------------+
         |                    |                    |
         v                    v                    v
+-----------------+  +-----------------+  +------------------+
|  QA_TRANSCRIPT  |  | SHIP30_FOR_30   |  | ARTIFACT_BUILDER |
|  Skill Handler  |  | Skill Handler   |  | Skill Handler    |
+--------+--------+  +--------+--------+  +--------+---------+
         |                    |                    |
         +--------------------+--------------------+
                              |
                              v
                  +-----------------------+
                  | Unified LLM Factory   |
                  | (Ollama/Claude/OpenAI)|
                  +-----------+-----------+
                              |
                              v
                  +-----------------------+
                  |   SSE Stream Output   |
                  +-----------------------+
```

---

## 5. API Router Specifications

### `POST /api/chat/stream`
Request Body:
```json
{
  "session_id": "uuid-v4-string",
  "message": "What is Brian Chesky's view on product management at Airbnb?",
  "llm_provider": "ollama",
  "model_name": "llama3:latest",
  "skill_mode": "auto"
}
```
Response Stream (SSE):
```
data: {"type": "token", "content": "Brian"}
data: {"type": "token", "content": " Chesky"}
data: {"type": "sources", "sources": [{"guest": "Brian Chesky", "title": "Brian Chesky’s new playbook"}]}
data: {"type": "artifact", "artifact": {"id": "art-1", "type": "markdown", "title": "Chesky PM Strategy Summary"}}
data: {"type": "done"}
```

---

## 6. Artifact Rendering Pipeline

1. **Extraction:** Assistant returns streaming markdown with embedded XML tag `<artifact type="html|markdown|code" title="...">...</artifact>`.
2. **Client Parsing:** React parser detects `<artifact>` tags, strips them from the inline chat message, and displays a interactive "View Artifact" badge.
3. **Split Drawer Mount:** Clicking the badge opens `ArtifactViewer.tsx` in a side-by-side split drawer.
4. **Sandboxed Execution:** HTML artifacts are rendered inside a sandboxed `<iframe>` with `srcDoc` isolation for maximum security and zero CSS leakage.
