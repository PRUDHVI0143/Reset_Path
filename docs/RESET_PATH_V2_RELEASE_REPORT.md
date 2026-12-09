# Reset Path 2.0 — Final Release & Validation Report

**Branch:** `reset-path-v2`  
**Release Status:** **Reset Path 2.0 Stable (All Security, Cloud PostgreSQL/pgvector/RLS, Live AI, and E2E Checks Passed; Human Studies Pending)**  
**Tagline:** *Understand your code. Discover your gaps. Build your future.*

---

## 1. Reset Path 1.0 vs. Reset Path 2.0

| Capability | Reset Path 1.0 (Legacy) | Reset Path 2.0 (Upgraded) |
| :--- | :--- | :--- |
| **Backend & Orchestration** | Single-agent rule script + Next.js serverless cache | FastAPI `/api/v2/*` + 10-role LangGraph `StateGraph` + SSE streaming |
| **AI Models** | Rule-based templates | `gemini-2.5-flash` primary + `openai/gpt-oss-20b` Groq failover + `BAAI/bge-small-en-v1.5` |
| **Skill Detection** | Substring keyword checks + `+18` base bonus | Deterministic AST/source parser + `EvidenceChecker` + 0–100 weighted alignment |
| **RAG & Coaching** | Not available | User-isolated hybrid semantic/lexical RAG (`Project Chat`, `Career Coach`, `Evidence Explorer`) |
| **Persistence** | `os.tmpdir()` + in-memory `Map` | SQLAlchemy ORM (`AgentRunV2`, `AnalysisReportV2`, `InterviewSessionV2`, `AIConversationV2`) + Supabase SQL/RLS migrations |

---

## 2. Verification Matrix (Separated by Environment)

### A. Automated Backend, Security & Build Verification (`PASSED`)
- `python -m pytest backend/tests -v`: **15 passed, 0 failed** (covering deterministic parsers, hybrid scoring, EvidenceChecker, RAG tenant isolation, BGE neural embeddings, prompt injection/rate limiting, invalid/expired/malformed JWT `401` rejection, cross-user `403` isolation, and HTTP `503` `LLMProviderError` resilience).
- `npx tsc --noEmit` (`0` errors) and `npm run build` (`15` routes + `88.8 kB` Middleware).
- **Secrets & Git Hygiene Scan**: `0` leaked credentials in tracked files (`git grep`), full Git history (`git log --all -S`), or `frontend/.next` production bundles; `.gitignore` covers `.env`, `.env.*`, `*.db`, `*.db.*`, `*.backup*`, and `*.log` (0 sensitive files tracked).

### B. Live AI, RAG & pgvector Verification (`PASSED`)
- **Gemini (`gemini-2.5-flash`)**: Live text, structured Pydantic JSON, LangGraph workflow, and RAG synthesis verified.
- **Groq (`openai/gpt-oss-20b`)**: Live text and automatic failover verified under simulated Gemini HTTP `503` failure.
- **GitHub REST API v3 (Authenticated)**: HTTP `200`, `5,000` req/hr.
- **BGE + `pgvector` Workflow Retrieval**: Real 384-dim `BAAI/bge-small-en-v1.5` embeddings persisted to `code_chunks_v2` (`embedding_vec vector(384)`, HNSW index) during `/api/v2/career/analyze` and retrieved via PostgreSQL `<=>` cosine distance inside `/api/v2/chat/project` (`mode=rag:gemini/gemini-2.5-flash`).
- **Provider Unavailability (`503`)**: Dual-provider `503` simulation raises `LLMProviderError` cleanly without unhandled server crashes.

### C. Cloud Supabase Integration & Security Audit (`PASSED — PROMOTED TO STABLE`)
- **Database Security Audit (33/33 Tables Protected)**: Fixed comment-splitting and missing ORM table grants in [database/security_policies.sql](file:///c:/Users/prudh/Desktop/Agant_00v1/database/security_policies.sql) so **all 33 `public` tables** now have `RLS=True` (`profiles_own`, `career_goals_own`, `skills_read_only` + least-privilege `REVOKE` on 19 normalized tables, plus full `REVOKE ALL FROM anon, authenticated, PUBLIC` + default-deny RLS on all 14 FastAPI SQLAlchemy tables). Verified `0` `SECURITY DEFINER` public functions and PostgREST blocking of `users`, `analysis_reports_v2`, and `code_chunks_v2`.
- **Two-User Cross-Tenant Isolation (PostgREST RLS + FastAPI Auth)**: Verified `INSERT`/`SELECT`/`UPDATE`/`DELETE` RLS isolation across two live Supabase Auth accounts, invalid/expired/malformed JWT `401` rejection in `backend/services/auth.py`, and independent FastAPI `401`/`403` ownership enforcement across reports, sharing, deletion, exports, interviews, project chat, and coach endpoints.
- **Authenticated Functional E2E (`Backend PostgreSQL + Live Playwright Chromium`)**: Verified session refresh, password recovery UI validation, GitHub/JD analysis, LangGraph execution, Evidence Explorer, resume generation, adaptive interviews, RAG project chat, Career Coach, learning roadmaps, progress tracking, history persistence, PDF (`%PDF-1.`) & DOCX (`word/document.xml`) exports, secure sharing, deletion (`404` + PostgreSQL row removed), and Light/Dark theme toggling with `0` page errors and `0` HTTP `5xx` responses.
- **Final Credential Rotation Check (`PASSED`)**: PostgreSQL connection (`PostgreSQL 17.12`, `pgvector 0.8.2`, `0` tables missing RLS across all 33 public tables), backend `/api/v2/health` (`200 OK`, `"database_backend": "postgresql"`), `/auth/me` roundtrip with updated `sb_publishable_...` key, replacement `.env` `sb_secret_` credential (`200 OK` on `/rest/v1/` and `/auth/v1/admin/users`), **revocation of both previously exposed `service_role` keys (`HTTP 401` on legacy `service_role` JWT and deleted intermediate `sb_secret_` key)**, and zero secret leaks across tracked files, Git history, and `frontend/.next` bundles all **PASSED**.

### D. Academic Human Evaluations (`PENDING`)
- Faculty/senior interview scoring agreement and 20-student usability study are documented in [CAPSTONE_EVALUATION_PROTOCOL.md](file:///c:/Users/prudh/Desktop/Agant_00v1/docs/CAPSTONE_EVALUATION_PROTOCOL.md) and remain **pending** human execution.

---

## 3. Complete 6-Model Benchmark (`frozen_test_70`, `n = 70`)

Evaluated via `python -m evaluation.eval_live_llm` (`18,852` tokens, `\$0.003719` total cost):

| Model | Macro P / R / F1 | Micro P / R / F1 | TP / FP / FN | Avg Latency (ms) |
| :--- | :---: | :---: | :---: | :---: |
| `Model_A_Keyword` | 0.3905 / 0.3214 / 0.3381 | 0.4074 / 0.3607 / 0.3826 | 44 / 64 / 78 | 0.01 |
| `Model_B_TFIDF` | 0.6238 / 0.3643 / 0.4443 | 0.8103 / 0.3852 / 0.5222 | 47 / 11 / 75 | 77.48 |
| `Model_C_BGE_TopK` | 0.6143 / 0.3571 / 0.4376 | 0.8704 / 0.3852 / 0.5341 | 47 / 7 / 75 | 29.70 |
| `Model_D_Standalone_LLM` | 0.9333 / 0.8762 / **0.8910** | 0.9091 / 0.9016 / **0.9053** | 110 / 11 / 12 | 3825.46 |
| `Model_E_Static_Evidence` | 0.9857 / 0.9738 / 0.9781 | 1.0000 / 0.9754 / 0.9875 | 119 / 0 / 3 | 0.44 |
| `Model_F_Agentic_Verified` | 0.9357 / 0.9429 / **0.9381** | 0.9380 / 0.9918 / **0.9642** | 121 / 8 / 1 | 3825.90 |

---

## 4. Remaining Limitations & Future Scope
- **Production Readiness**: **Reset Path 2.0 Stable** — ready for manual GitHub push and Vercel/Render deployment when explicitly approved (`render.yaml` and `frontend/vercel.json` configured).
- **Tree-sitter**: Python uses native `ast`; JS/TS/Java/C++/C#/Go/Kotlin use structural regex parsing (full Tree-sitter bindings can be added in a future release).
- **Dataset Scope**: `skills_100.py` consists of 100 manually constructed representative snippets (30 validation + 70 frozen test); expanding to 20–30 full scraped repositories is future work.
