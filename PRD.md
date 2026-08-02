# Product Requirements Document (PRD)
## Project Name: The Lenny Growth Assistant

---

## 1. Executive Summary & Vision

**The Lenny Growth Assistant** is an AI-powered, full-stack workspace application designed for Product Managers, Growth Leads, Founders, and Product Marketers. It ingests the rich corpus of transcripts from *Lenny's Podcast* (over 300 interviews with world-class product leaders like Brian Chesky, Marty Cagan, Elena Verna, and Shreyas Doshi) and acts as an intelligent co-pilot.

The application serves three primary jobs-to-be-done:
1. **Grounded Podcast Q&A:** Answering strategic growth, retention, monetization, and leadership questions strictly backed by insights and citations from Lenny's guest speakers.
2. **Ship30for30 Content Generation:** Synthesizing complex product strategies into highly structured, high-performing 1,250-word "Atomic Essays" designed using the Ship30for30 framework (punchy hooks, skimmable bolding, actionable bullet points, framework breakdown, key takeaways).
3. **Interactive Workspace Artifacts:** Seamlessly generating code, HTML/CSS components, and Markdown strategy documents rendered side-by-side in a split-screen Claude-style Artifact Viewer.

---

## 2. Software Factory Methodology & Engineering Standards

The development of this project adheres to modern software factory practices inspired by **Matt Pocock's TypeScript & AI Engineering Principles** and **Compound Engineering**:

1. **Strict Type Safety:** Full TypeScript end-to-end (frontend) paired with Pydantic v2 schemas and SQLAlchemy 2.0 type hints (backend).
2. **Modular Skill Architecture:** Agent capabilities are decoupled into discrete, testable "Skill Handlers" rather than monolithic prompt chains.
3. **Resilient Dual Engine:** Native support for local LLMs (via Ollama REST API) alongside cloud LLMs (Anthropic Claude, OpenAI), ensuring 100% offline capability for local evaluations.
4. **Zero-Lockin Database Layer:** Dual PostgreSQL (Supabase/Railway) and SQLite engine with automatic schema migrations.

---

## 3. Core Capabilities & User Flows

```
 +-----------------------------------------------------------------------------------+
 |                                   USER INTERFACE                                  |
 |  +--------------------+  +---------------------------------+  +----------------+  |
 |  | Sidebar / History  |  | Main Chat & Stream Container    |  | Split Artifact |  |
 |  | - New Chat         |  | - LLM Engine Toggle (Cloud/Local|  |   Viewer UI    |  |
 |  | - Sessions List    |  | - Skill Badges                  |  | - Live Preview |  |
 |  | - Ingest Status    |  | - Message Stream + Citations    |  | - Code View    |  |
 |  +--------------------+  +---------------------------------+  +----------------+  |
 +----------------------------------------+------------------------------------------+
                                          | HTTP / SSE Stream
                                          v
 +-----------------------------------------------------------------------------------+
 |                                 FASTAPI BACKEND                                   |
 |  +-------------------+  +------------------------+  +--------------------------+  |
 |  | Session Manager   |  | Agent Router & Skills  |  | Hybrid RAG Engine        |  |
 |  | (Postgres/SQLite) |  | (Q&A, Ship30, Artifact)|  | (BM25 + Semantic Vector) |  |
 |  +-------------------+  +------------------------+  +--------------------------+  |
 +----------------------------------------+------------------------------------------+
                                          | Unified Provider Bridge
                                          v
                         +---------------------------------+
                         | LLM ENGINES: Ollama / Claude /  |
                         | OpenAI                          |
                         +---------------------------------+
```

### 3.1 Session & Chat Management
- **New Chat Generation:** Users can create isolated chat sessions at any time.
- **Context Isolation:** Each session maintains its own message history, active LLM model selection, and generated artifacts.
- **Persistence:** Conversations are asynchronously saved to PostgreSQL / SQLite.

### 3.2 Dynamic LLM Engine Selector
- **Local Engine (Ollama):** Supports models like `llama3`, `mistral`, `qwen2.5`, `phi3` running on `http://localhost:11434`.
- **Cloud Engine:** Supports Anthropic Claude (`claude-3-5-sonnet-20241022`) and OpenAI (`gpt-4o`).
- **Dynamic Switching:** Users can toggle engines mid-session via top-bar UI or API endpoint.

### 3.3 Skill 1: Grounded Transcript Q&A
- **Strict Evidence Grounding:** Answers are synthesized exclusively from top-K matching transcript chunks.
- **Source Citations:** Includes explicit citation cards showing:
  - Guest Name
  - Episode Title
  - Direct timestamped/paraphrased excerpt link

### 3.4 Skill 2: Ship30for30 Essay Synthesizer
- **Atomic Essay Architecture:**
  - **Hook:** Irresistible one-line opening that states the problem.
  - **The Core Problem:** Why traditional advice fails.
  - **The 3-Step Framework:** Actionable breakdown with bullet points and bold emphasis.
  - **Case Study:** Real example from Lenny's guest (e.g. Airbnb, Figma, Stripe).
  - **The Golden Takeaway:** One-sentence summary.
- **Length Constraint:** Synthesizes ~1,250 words formatted for maximum skimmability.

### 3.5 Skill 3: Interactive Artifact Generation & Viewer UI
- **Artifact Tag Protocol:** The assistant emits artifacts using structured XML tags:
  ```xml
  <artifact id="art-01" type="html" title="Growth Metric Calculator">
  <!-- Code or Markdown content here -->
  </artifact>
  ```
- **Split Drawer UI:**
  - **Side-by-Side View:** Workspace opens a drawer alongside the chat stream.
  - **Live Sandboxed Preview:** Executes HTML/CSS/JS inside a secure `<iframe>`.
  - **Code View:** Highlights syntax with copy-to-clipboard functionality.

---

## 4. Non-Functional Requirements & Performance Targets

| Metric | Target | Notes |
|---|---|---|
| **Local LLM Response Latency** | < 2.5s to first token | Depends on hardware & Ollama model |
| **Cloud Response Streaming** | < 400ms to first token | Server-Sent Events (SSE) |
| **Search Retrieval Speed** | < 150ms for Top-5 chunks | In-memory BM25 + Vector Index |
| **Database Persistence** | Async non-blocking | SQLAlchemy + AsyncPG / AsyncSQLite |
| **UI FPS** | 60 FPS smooth transitions | CSS hardware acceleration & React optimization |

---

## 5. Delivery Checklist

- [x] Product Requirements Document (`PRD.md`)
- [x] Architecture Specification (`architecture.md`)
- [x] UI/UX Design System (`design.md`)
- [x] Local Deployment Guide (`README.md`)
- [x] Agent Log Transcripts (`logs/agent_transcripts/`)
- [x] FastAPI Async Server (`backend/`)
- [x] React TypeScript Frontend (`frontend/`)
