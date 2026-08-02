# 🚀 The Lenny Growth Assistant

An AI-powered conversational workspace and content generation assistant built over transcripts from **Lenny's Podcast**. Ask complex product management, growth, retention, and leadership questions, synthesize answers into **Ship30for30-style atomic essays (~1,250 words)**, and view interactive code/HTML artifacts side-by-side in a modern split-pane UI.

---

## 📸 Key Features & Capabilities

- **🎙️ Grounded Podcast Q&A Agent:** Answers strictly grounded in insights from 300+ Lenny's Podcast transcripts with explicit guest & episode citations.
- **✍️ Ship30for30 Content Generator Skill:** Synthesizes strategies into ~1,250-word atomic essays featuring punchy hooks, skimmable bold text, structured bullet points, and actionable takeaways.
- **🎛️ Dynamic LLM Toggle Switch (Cloud & Local):** Seamlessly switch between **Local Ollama** (e.g. `llama3`, `mistral`, `qwen2.5`) and **Cloud Providers** (Anthropic Claude, OpenAI).
- **🎨 Claude-Style Artifact Viewer:** Renders generated HTML/CSS components, Markdown strategy docs, and code snippets side-by-side in a sandboxed live preview drawer.
- **💬 Session Management:** Full session persistence with "New Chat" functionality backed by PostgreSQL (Supabase/Railway) or SQLite fallback.

---

## 🛠️ Tech Stack & Architecture Overview

- **Backend:** FastAPI (Async Python 3.10), Pydantic v2, SQLAlchemy 2.0.
- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS / Custom Glassmorphism Tokens, Lucide Icons, React Markdown.
- **Database:** PostgreSQL (Supabase / Railway) with automatic SQLite fallback (`lenny_growth.db`).
- **LLM Engine:** Local Ollama REST API, Anthropic Claude SDK (`anthropic`), OpenAI SDK (`openai`).
- **RAG Retriever:** Hybrid BM25 + Vector Semantic Search over transcript chunks.

---

## 📋 Prerequisites & Local Setup Guide

### 1. Requirements
- **Python:** Python 3.10+ installed.
- **Node.js:** Node.js v18+ & `npm` installed.
- **Ollama (Mandatory for Local Demo):** Download and install from [ollama.com](https://ollama.com/). Pull a local model:
  ```bash
  ollama pull llama3:latest
  ```

### 2. Environment Variables Configuration
Create a `.env` file in the root directory:

```env
# Application Settings
APP_ENV=development
PORT=8000

# LLM Providers Config
DEFAULT_LLM_PROVIDER=ollama  # Options: ollama, claude, openai
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_MODEL=llama3:latest

# Cloud API Keys (Optional for Cloud Mode)
ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENAI_API_KEY=your_openai_api_key_here

# Database Configuration (Optional Remote PostgreSQL: Supabase / Railway)
# If left blank or unset, automatically defaults to local SQLite database (lenny_growth.db)
DATABASE_URL=
```

---

## 🚀 Running the Application Locally

### Step 1: Start Local Ollama Engine
Ensure Ollama is running on your machine:
```bash
ollama run llama3:latest
```

### Step 2: Set Up Backend & Run Ingestion
From the project root directory:

```bash
# Create virtual environment (optional)
python -m venv venv
# Activate on Windows:
venv\Scripts\activate

# Install Python dependencies
pip install -r backend/requirements.txt

# Run transcript ingestion & build search index
python -m backend.rag.ingest

# Launch FastAPI backend server
python -m uvicorn backend.main:app --reload --port 8000
```
Backend API will be running at `http://localhost:8000` (Docs at `http://localhost:8000/docs`).

### Step 3: Set Up & Launch Frontend
Open a new terminal window:

```bash
cd frontend
npm install
npm run dev
```
Frontend application will be accessible at `http://localhost:5173`.

---

## 🧪 Testing & Verification

1. **Test Session Creation:** Click **"+ New Chat"** in the sidebar.
2. **Test Transcript Q&A:** Type `"What is Brian Chesky's product management strategy at Airbnb?"` and verify source citations.
3. **Test Ship30for30 Essay Skill:** Select the **"Ship30for30 Essay"** skill badge and prompt: `"Write an atomic essay on PLG growth loops based on Elena Verna's advice."`
4. **Test Artifact Viewer:** Ask `"Generate an HTML interactive retention calculator component"` and click **"View Artifact"** to view the live sandboxed `<iframe>` preview.

---

## 📁 Repository Structure

```
.
├── PRD.md                         # Product Requirements Document
├── architecture.md               # System & Database Architecture
├── design.md                     # UI/UX Design System Guide
├── README.md                     # Deployment & Setup Guide
├── logs/                          # Agent Trajectory Logs
│   └── agent_transcripts/
│       └── transcript_01_init.md
├── backend/                      # FastAPI Python Application
│   ├── main.py                   # FastAPI Application Entrypoint
│   ├── config.py                 # Pydantic Config & Env Settings
│   ├── database.py               # Async DB Connection (Postgres/SQLite)
│   ├── models.py                 # DB Schemas & ORM Models
│   ├── rag/
│   │   ├── ingest.py             # Transcript Parser & Chunker
│   │   └── retriever.py          # Hybrid BM25 + Vector Search Engine
│   ├── agents/
│   │   ├── llm_factory.py        # Unified Ollama / Claude / OpenAI API
│   │   ├── router.py             # Agent Intent Dispatcher
│   │   └── skills/               # Skill Handlers (Q&A, Ship30, Artifact)
│   └── routers/                  # API Endpoints (Chat, Sessions, Settings)
└── frontend/                     # React 18 + TypeScript + Vite UI
    ├── src/
    │   ├── components/           # Sidebar, Workspace, ArtifactViewer
    │   ├── services/             # API Client & SSE Stream Handler
    │   ├── App.tsx               # Main Application Layout
    │   └── index.css             # Glassmorphism Design System CSS
    └── package.json
```

---

## 🎥 Video Demo & Submission
- YouTube Demo Video: *[Insert Video URL]*
