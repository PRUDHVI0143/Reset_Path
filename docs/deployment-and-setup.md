# Reset Path 2.0 — Setup, API Keys, Database Migration & Deployment Guide

## 1. Obtaining Required API Keys

1. **Gemini API Key (Primary LLM)**
   - Visit Google AI Studio (`https://aistudio.google.com/apikey`), create an API key, and set `GEMINI_API_KEY=...` and `GEMINI_MODEL=gemini-2.5-flash` in `.env`.
2. **Groq API Key (Optional Fallback LLM)**
   - Visit Groq Console (`https://console.groq.com/keys`), generate an API key, and set `GROQ_API_KEY=...` and `GROQ_MODEL=llama-3.3-70b-versatile`.
3. **GitHub Personal Access Token (Recommended)**
   - In GitHub Settings → Developer settings → Personal access tokens (Fine-grained or Classic with `public_repo` read-only access), set `GITHUB_TOKEN=...` to raise the API limit from 60 to 5,000 requests/hour.
4. **Supabase (PostgreSQL + pgvector + Auth)**
   - Create a Supabase project, copy Project URL (`SUPABASE_URL`), `anon` key (`SUPABASE_ANON_KEY`), `service_role` key (`SUPABASE_SERVICE_ROLE_KEY`, **server-side only**), and PostgreSQL connection string (`DATABASE_URL=postgresql+asyncpg://...`).

## 2. Database Migration & RLS Hardening (Supabase)

Run the SQL files in order inside the Supabase SQL Editor (or `psql` / `asyncpg`):
1. `database/migrations/001_reset_path_v2.sql` (enables `pgvector`, creates 19 normalized v2 tables and vector indexes)
2. Ensure FastAPI `init_db()` has initialized SQLAlchemy tables, then apply `database/security_policies.sql` (enables RLS across all 33 `public` tables, configures strict `auth.uid()` policies, and revokes untrusted `anon`/`authenticated` PostgREST access from backend-managed SQLAlchemy tables).

For local Windows development without Supabase, `DATABASE_URL=sqlite+aiosqlite:///./resetpath_v2.db` initializes automatically on FastAPI startup. When `DATABASE_URL` points to PostgreSQL, Reset Path 2.0 never silently falls back to SQLite and uses `pool_pre_ping=True`, `pool_size=5`, `max_overflow=10`, and `statement_cache_size=0` for Supabase Session Pooler compatibility.

## 3. Windows & VS Code Local Development

```powershell
# Backend
python -m pip install -r backend/requirements.txt
uvicorn backend.main:app --reload --port 8000

# Frontend (new terminal, configure frontend/.env.local)
cd frontend
npm install
npm run dev
```

## 4. Production Deployment (Vercel + Render + Supabase)

- **Supabase (Auth + PostgreSQL + pgvector)**:
  - Use the Session Pooler URI (`postgresql+asyncpg://postgres.<ref>:<URL_ENCODED_PW>@aws-0-<region>.pooler.supabase.com:5432/postgres`).
  - Keep `SUPABASE_SERVICE_ROLE_KEY` and `DATABASE_URL` strictly server-side; rotate exposed keys immediately via Supabase Project Settings → API Keys / Database.
- **Frontend (Vercel)**:
  - Root Directory: `frontend` (`frontend/vercel.json`).
  - Required env vars (HTTPS): `NEXT_PUBLIC_API_URL=https://<your-render-service>.onrender.com`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY` (or `anon` key).
- **Backend (Render)**:
  - Blueprint: `render.yaml` (`plan: standard` with **2 GB RAM** recommended for CPU PyTorch + `BAAI/bge-small-en-v1.5`, health check `/api/v2/health`).
  - Required env vars: `ENVIRONMENT=production`, `GEMINI_API_KEY`, `GROQ_API_KEY`, `GROQ_MODEL=openai/gpt-oss-20b`, `GITHUB_TOKEN`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, `SECRET_KEY` (auto-generated in `render.yaml`), `RATE_LIMIT_PER_MINUTE=60`, and `FRONTEND_URL=https://<your-vercel-domain>` (controls strict CORS allowlist in production).
