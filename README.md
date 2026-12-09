# Reset Path 2.0

**Tagline:** *Understand your code. Discover your gaps. Build your future.*

Reset Path 2.0 is an evidence-based Agentic AI Career Intelligence and Adaptive Coaching Platform. It analyzes public GitHub source code, parses real job descriptions, computes deterministic skill-alignment scores, verifies resume claims against source-code citations, and provides RAG-powered **Chat with My Project**, **AI Career Coach**, and **Adaptive Interview** workflows.

## Architecture

```text
Student / User
      |
Next.js Frontend (Soft Mint Light / Midnight Blue & Violet Dark)
      |
FastAPI Gateway (/api/v2/* + SSE Streaming)
      |
LangGraph Supervisor (Plan -> Act -> Observe -> Check -> Adapt)
      |
Multi-Agent System (Code Analyst, Job Analyst, Skill Matcher, Resume, Coach, Interviewer, Evidence Checker)
      |
Model Router (Gemini Flash Primary / Groq Llama Optional Fallback)
      |
GitHub REST Tools + Static AST/Code Parser + User-Isolated Hybrid RAG
      |
Supabase PostgreSQL + pgvector (RLS Enabled)
```

## Windows Development Setup

### 1. Environment Variables
Copy `.env.example` to `.env` and configure your keys (`GEMINI_API_KEY`, `GROQ_API_KEY`, `GITHUB_TOKEN`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, and `DATABASE_URL`). For the frontend, copy `frontend/.env.local.example` or set `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY`, and `NEXT_PUBLIC_API_URL` in `frontend/.env.local`.

### 2. Backend (FastAPI + LangGraph)
```powershell
python -m pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000
```

### 3. Frontend (Next.js)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000`.

### 4. Run Tests & Evaluation
```powershell
python -m pytest backend/tests -v
python -m evaluation.eval_live_llm
```

## Known Limitations & Active Models
- **Primary LLM**: `gemini-2.5-flash` (Google Gemini REST API via `X-goog-api-key`).
- **Fallback LLM**: `openai/gpt-oss-20b` (Groq API, with automatic failover verified).
- **Embeddings**: `BAAI/bge-small-en-v1.5` (384-dim CPU PyTorch + Supabase PostgreSQL `pgvector` HNSW/IVFFlat retrieval).
- **Database & Auth**: Supabase PostgreSQL 17.12 (`pgvector 0.8.2`, RLS enabled across all 33 public tables) and Supabase SSR Auth (`@supabase/ssr` + GoTrue JWT verification) are active and verified; local SQLite (`SQLAlchemy` async) remains supported for offline local development.
- **70-Sample Benchmark (`frozen_test_70`)**: `Model_D` Micro F1 `0.9053`, `Model_E` Micro F1 `0.9875`, `Model_F` Micro F1 `0.9642` (`18,852` tokens, `\$0.003719`).
- **Release Status & Pending Academic Evaluations**: Technical release is **Reset Path 2.0 Stable** (credential rotation, 33/33 RLS tables, `pgvector` HNSW retrieval, `15/15` backend tests, and authenticated Playwright E2E verified). Faculty interview scoring agreement and 20-student SUS usability studies remain **Pending**.
