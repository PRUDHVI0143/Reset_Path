# Reset Path 2.0 — Zero-Cost Production & Demonstration Deployment Guide

**Deployment Branch:** `deploy/zero-cost` (branched from `reset-path-v2`, preserving `main` and tag `v2.0.0`)

---

## 1. Phase 1 — Empirical Backend Footprint & Free-Tier Feasibility

Measured directly on the local Reset Path 2.0 backend (`Python 3.13`, `BAAI/bge-small-en-v1.5`, FastAPI + LangGraph):

| Metric | Measured Value |
| :--- | :--- |
| FastAPI App Import / Startup Time | **5.30 s** |
| Backend RSS Before BGE Load | **236.1 MB** (`238.1 MB` peak) |
| `BAAI/bge-small-en-v1.5` Load Time | **11.30 s** |
| Backend RSS After BGE Load | **510.2 MB** (`512.0 MB` peak) |
| BGE 2-Text Inference Latency (CPU) | **57.6 ms** |
| Peak RSS After Inference | **596.1 MB** (`596.0 MB` RSS) |
| Disk Usage (`BAAI/bge-small-en-v1.5` Cache + `transformers`) | **256.4 MB** + **86.3 MB** |
| Local `torch` Disk Footprint | **513.9 MB** *(CPU-only Linux wheel saves ~2 GB CUDA libs)* |

### Free Platform Evaluation

| Platform | Resources & Limits | Verdict for Reset Path 2.0 | Cost |
| :--- | :--- | :--- | :--- |
| **Render Free** | **512 MB RAM**, 0.1 CPU, 15-min spin-down (~50s cold start) | **Not Suitable (OOM Risk)** — Backend reaches **596.1 MB** RSS after BGE inference (>512 MB cap). | \$0/mo |
| **Hugging Face Spaces (`CPU Basic`, Docker SDK)** | **16 GB RAM**, 2 vCPU, 50 GB ephemeral disk, port `7860`, 48h sleep | **Technically Ideal, Account Policy Check Required** — 16 GB RAM fits easily, but Hugging Face now requires **PRO (\$9/mo)** to create *new* Docker Spaces on standard personal accounts unless otherwise eligible. | \$0 hardware (PRO \$9/mo if gated) |
| **Oracle Cloud Always Free (Ampere ARM VM)** | Up to **12–24 GB RAM**, 2–4 ARM OCPUs | **Best $0 Cloud Docker Host** — Runs our `Dockerfile` 24/7 with zero OOM; requires card verification (no charge) and manual Linux setup. | **\$0/mo** |
| **Cloudflare Tunnel + Local FastAPI** *(Phase 5 Fallback)* | Full local CPU/RAM, HTTPS `*.trycloudflare.com` | **Best $0 Card-Free Student Demo** — Runs full BGE + `pgvector` + LangGraph locally behind HTTPS; requires laptop online during demos. | **\$0/mo** |
| **Vercel Hobby (Frontend)** | 100 GB transfer, 2 GB serverless RAM, non-commercial personal use | **Suitable (Frontend)** — Separate project preserves Reset Path 1.0. | **\$0/mo** |
| **Supabase Free (PostgreSQL + pgvector + Auth)** | 500 MB DB, 50K MAUs, pauses after 7 days inactivity | **Suitable & Live** — Current DB + Auth tier. | **\$0/mo** |

---

## 2. Phase 2 — Docker / Cloud Backend Setup (`Dockerfile`)

The `deploy/zero-cost` branch includes a CPU-only production [Dockerfile](file:///c:/Users/prudh/Desktop/Agant_00v1/Dockerfile):
- Installs **CPU-only PyTorch** (`https://download.pytorch.org/whl/cpu`) so no CUDA blobs are pulled.
- Pre-downloads `BAAI/bge-small-en-v1.5` during build into `/home/user/.cache/huggingface` under non-root UID `1000`.
- Warms BGE asynchronously on startup (`PRELOAD_BGE=true`) while `/api/v2/health` responds `200 OK` immediately.
- Binds `0.0.0.0:${PORT:-7860}` with `--workers 1` (`~596 MB` peak RAM) and adds `X-Accel-Buffering: no` for authenticated SSE streaming.

### Required Secret Environment Variables (Set in Host Dashboard — Never Commit)
- `GEMINI_API_KEY`, `GROQ_API_KEY`, `GROQ_MODEL=openai/gpt-oss-20b`, `GITHUB_TOKEN`
- `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`
- `SECRET_KEY` (strong random string), `ENVIRONMENT=production`, `RATE_LIMIT_PER_MINUTE=60`
- `FRONTEND_URL=https://<your-v2-vercel-domain>.vercel.app` (and optional `CORS_ORIGIN_REGEX=https://reset-path.*\.vercel\.app`)

### Deploying on Hugging Face Spaces (If Eligible) or Oracle Cloud ARM Free VM
- **Hugging Face Spaces**: Create a Docker Space (`app_port: 7860` if Space README YAML is added in the Space repo), push `deploy/zero-cost`, add the secrets above under **Space Settings → Variables and secrets**. Public backend URL: `https://<hf-user>-<space-name>.hf.space`.
- **Oracle Cloud Always Free VM**: Provision Ubuntu ARM64 VM, open ingress TCP `443` (with Caddy/Nginx TLS reverse proxy) → container port `7860`, clone `deploy/zero-cost`, run `docker build -t reset-path-v2 . && docker run -d --restart unless-stopped -p 7860:7860 --env-file .env reset-path-v2`.

---

## 3. Phase 3 — Vercel Hobby Frontend (Separate Project)

1. Import `PRUDHVI0143/Reset_Path`, branch **`reset-path-v2`** (or `deploy/zero-cost`), **Root Directory: `frontend`** — keep your existing Reset Path 1.0 Vercel project untouched.
2. Set environment variables in Vercel:
   - `NEXT_PUBLIC_API_URL=https://<your-public-backend-url>`
   - `NEXT_PUBLIC_SUPABASE_URL=https://ksrnkeuzxpkrwvkmlpzf.supabase.co`
   - `NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY=sb_publishable_fHf_gY8W7fO0PfgXwHD0fQ_-kru5QQK`
3. In **Supabase Dashboard → Authentication → URL Configuration**, add `https://<your-v2-vercel-domain>/**` to **Redirect URLs**.

---

## 4. Phase 5 — Zero-Cost No-Card Demonstration Fallback (Vercel + Cloudflare Tunnel)

If Hugging Face Spaces prompts for PRO (\$9/mo) and you do not have a card for Oracle Cloud:
1. Install Cloudflare Tunnel:
   ```powershell
   winget install Cloudflare.cloudflared
   ```
2. Add `CORS_ORIGIN_REGEX=https://reset-path.*\.vercel\.app` to local `.env` (or add your Vercel URL to `FRONTEND_URL`).
3. Start the backend + HTTPS tunnel:
   ```powershell
   .\scripts\start_zero_cost_tunnel.ps1 -Port 8000
   ```
4. Copy the generated `https://<random>.trycloudflare.com` HTTPS URL into Vercel `NEXT_PUBLIC_API_URL` and redeploy the separate Vercel v2 project.
   - **Limitations**: Your PC/laptop must remain powered on with `start_zero_cost_tunnel.ps1` running during demos, and quick tunnel URLs rotate on restart unless bound to a free Cloudflare Named Tunnel.

---

## 5. Rollback Instructions
1. Reset Path 1.0 (`main` branch + original Vercel deployment) remains completely isolated and unaffected.
2. Git rollback to Reset Path 2.0 release tag: `git checkout v2.0.0` (or `git checkout main` for v1.0).
3. Delete or pause the separate Vercel v2 project / Docker container / Cloudflare tunnel cleanly without affecting Supabase schema or `main`.
