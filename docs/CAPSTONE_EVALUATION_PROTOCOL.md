# Reset Path 2.0 — Capstone Evaluation Protocol & Status

This document defines reproducible evaluation procedures for the academic/capstone deliverables. **Human evaluation tasks are explicitly marked `Pending` until actual participants complete them.**

---

## 1. Automated Skill Detection & Hybrid Verification (`Completed`)
- **Script**: `python -m evaluation.eval_live_llm` (evaluates `frozen_test_70`, `n = 70`).
- **Frozen Results (`18,852` tokens, `\$0.003719`)**:
  - `Model_A_Keyword`: Macro F1 `0.3381`, Micro F1 `0.3826`
  - `Model_B_TFIDF`: Macro F1 `0.4443`, Micro F1 `0.5222`
  - `Model_C_BGE_TopK` (`BAAI/bge-small-en-v1.5`): Macro F1 `0.4376`, Micro F1 `0.5341` (`FP` reduced `1,090 → 7`)
  - `Model_D_Standalone_LLM` (`gemini-2.5-flash` / `openai/gpt-oss-20b`): Macro F1 `0.8910`, Micro F1 `0.9053`
  - `Model_E_Static_Evidence`: Macro F1 `0.9781`, Micro F1 `0.9875` (`0` FP)
  - `Model_F_Agentic_Verified`: Macro F1 `0.9381`, Micro F1 `0.9642`
- **Production Cloud Integration (`Completed`)**: Live `BAAI/bge-small-en-v1.5` (384-dim) + Supabase PostgreSQL `pgvector` HNSW retrieval verified inside `/api/v2/career/analyze` and `/api/v2/chat/project`.

---

## 2. Unsupported Claim Comparison With vs. Without Evidence Checker (`Automated Verified / Extended Audit Pending`)
- **Automated Verification (`test_evidence_checker_flags_unverified_metrics`)**: `EvidenceChecker.verify_resume_bullets` deterministically strips unverified quantitative claims (e.g., fabricated QPS/latency/uptime) and `verify_evidences` achieved `99.17%` citation validity on `frozen_test_70`.
- **Extended Real-Repository Audit**: **Pending** manual annotation of 20–30 full external student repositories.

---

## 3. Interview Scoring Agreement vs. Faculty / Senior Reviewers (`Pending Human Evaluation`)
- **Procedure**:
  1. Select 15–20 recorded answers from `/api/v2/interview/answer` across technical, behavioral, and project-defense modes.
  2. Have 2 faculty or senior reviewers score each answer independently (0–100) on Technical Correctness, Clarity, and Depth using the same rubric.
  3. Compute Pearson/Spearman correlation and Mean Absolute Error (MAE) between AI rubric scores and human reviewer averages.
- **Status**: **Pending** — no human/faculty scores have been collected yet.

---

## 4. Student Usability Study (`n >= 20`, `Pending Human Evaluation`)
- **Procedure**:
  1. Have at least 20 students run the full flow (GitHub analysis → Evidence Explorer → Resume Studio → Project Chat → Career Coach → Mock Interview).
  2. Collect System Usability Scale (SUS) scores and qualitative feedback on citation trust and clarity.
- **Status**: **Pending** — no participant sessions have been conducted yet.
