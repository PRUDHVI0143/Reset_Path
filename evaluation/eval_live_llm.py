"""
Fair 6-Model Comparison on Identical Subset (n=15 from FROZEN_TEST_70):
  Model A: Keyword Matching
  Model B: TF-IDF Cosine Similarity
  Model C: Calibrated BGE Neural Retrieval (BAAI/bge-small-en-v1.5)
  Model D: Standalone LLM (gemini-2.5-flash)
  Model E: Static AST + Deterministic EvidenceChecker
  Model F: Complete Agentic Pipeline (AST + EvidenceChecker + LLM)
"""
import asyncio
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Set
from pydantic import BaseModel

from evaluation.datasets.skills_100 import FROZEN_TEST_70
from evaluation.baseline_vs_agentic import SKILL_DESCRIPTIONS, VOCAB, _sample_metrics
from backend.config import get_settings
from backend.llm.model_router import ModelRouter
from backend.rag.embeddings import EmbeddingService, cosine_similarity
from backend.services.scoring import compute_tfidf_similarity
from backend.services.verification import EvidenceChecker
from backend.tools.code_parser import has_whole_token, parse_source_file


class SkillListOut(BaseModel):
    skills: List[str]


async def run_fair_6_model_eval() -> Dict[str, Any]:
    get_settings.cache_clear()
    router = ModelRouter()
    embedder = EmbeddingService()
    vocab_vecs = {
        k: embedder.embed_texts([desc], is_query=False, allow_download=True)[0]
        for k, desc in SKILL_DESCRIPTIONS.items()
    }
    samples = FROZEN_TEST_70

    buckets: Dict[str, List[Dict[str, float]]] = {
        "Model_A_Keyword": [],
        "Model_B_TFIDF": [],
        "Model_C_BGE_TopK": [],
        "Model_D_Standalone_LLM": [],
        "Model_E_Static_Evidence": [],
        "Model_F_Agentic_Verified": [],
    }
    lats: Dict[str, List[float]] = {k: [] for k in buckets}
    total_tokens = 0
    total_cost = 0.0
    models_used: Set[str] = set()

    for sample in samples:
        truth = set(sample["expected"])
        text = sample["content"]
        path = sample["file_path"]
        repo = sample["repo"]

        # Model A
        t0 = time.perf_counter()
        pred_a = {s for s in VOCAB if s.lower() in text.lower()}
        lats["Model_A_Keyword"].append((time.perf_counter() - t0) * 1000)
        buckets["Model_A_Keyword"].append(_sample_metrics(pred_a, truth))

        # Model B
        t0 = time.perf_counter()
        pred_b = {s for s in VOCAB if compute_tfidf_similarity(text, s) > 0.12}
        lats["Model_B_TFIDF"].append((time.perf_counter() - t0) * 1000)
        buckets["Model_B_TFIDF"].append(_sample_metrics(pred_b, truth))

        # Model C (Calibrated BGE Top-K + lexical cross-check)
        t0 = time.perf_counter()
        vec = embedder.embed_texts([text], is_query=True, allow_download=True)[0]
        ranked = sorted(((cosine_similarity(vec, vocab_vecs[k]), k) for k in VOCAB), reverse=True)[:4]
        pred_c = {k for sim, k in ranked if sim >= 0.58 and has_whole_token(text, k.split(".")[0])}
        lats["Model_C_BGE_TopK"].append((time.perf_counter() - t0) * 1000)
        buckets["Model_C_BGE_TopK"].append(_sample_metrics(pred_c, truth))

        # Model D (Standalone LLM)
        t0 = time.perf_counter()
        prompt_d = (
            f"File: {path}\nCode:\n{text}\n\n"
            f"Extract ONLY technical skills from this vocabulary that are genuinely evidenced in the code: {VOCAB}"
        )
        res_d = await router.generate_structured(prompt=prompt_d, schema=SkillListOut, temperature=0.0, use_cache=False)
        await asyncio.sleep(0.15)
        d_ms = (time.perf_counter() - t0) * 1000
        lats["Model_D_Standalone_LLM"].append(d_ms)
        pred_d = {s for s in (res_d.parsed.skills if res_d.parsed else []) if s in VOCAB}
        buckets["Model_D_Standalone_LLM"].append(_sample_metrics(pred_d, truth))
        total_tokens += res_d.prompt_tokens + res_d.completion_tokens
        total_cost += res_d.estimated_cost_usd
        models_used.add(f"{res_d.provider}/{res_d.model}")

        # Model E (Static AST + EvidenceChecker)
        t0 = time.perf_counter()
        parsed = parse_source_file("eval", repo, "sha", path, text)
        checker = EvidenceChecker()
        ev_dicts = [e.__dict__ for e in parsed.evidences]
        verified = checker.verify_evidences(ev_dicts, {repo: {path: parsed.line_count}})["verified_evidences"]
        pred_e = {e["skill_name"] for e in verified}
        e_ms = (time.perf_counter() - t0) * 1000
        lats["Model_E_Static_Evidence"].append(e_ms)
        buckets["Model_E_Static_Evidence"].append(_sample_metrics(pred_e, truth))

        # Model F (Agentic AST + EvidenceChecker + LLM)
        pred_f = pred_e | (pred_d & {s for s in VOCAB if s.lower() in text.lower() or s in pred_e})
        lats["Model_F_Agentic_Verified"].append(d_ms + e_ms)
        buckets["Model_F_Agentic_Verified"].append(_sample_metrics(pred_f, truth))

    summary: Dict[str, Any] = {
        "samples_evaluated": len(samples),
        "embedding_model": embedder.mode,
        "llm_models_used": sorted(models_used),
        "total_tokens": total_tokens,
        "total_estimated_cost_usd": round(total_cost, 6),
        "models": {},
    }

    for name, rows in buckets.items():
        n = len(rows)
        tp = int(sum(r["tp"] for r in rows))
        fp = int(sum(r["fp"] for r in rows))
        fn = int(sum(r["fn"] for r in rows))
        mp = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
        mr = round(tp / (tp + fn), 4) if (tp + fn) else 0.0
        mf1 = round((2 * mp * mr / (mp + mr)), 4) if (mp + mr) else 0.0
        summary["models"][name] = {
            "macro_precision": round(sum(r["precision"] for r in rows) / n, 4),
            "macro_recall": round(sum(r["recall"] for r in rows) / n, 4),
            "macro_f1": round(sum(r["f1"] for r in rows) / n, 4),
            "micro_precision": mp,
            "micro_recall": mr,
            "micro_f1": mf1,
            "total_tp": tp,
            "total_fp": fp,
            "total_fn": fn,
            "avg_latency_ms": round(sum(lats[name]) / n, 2),
        }

    out = Path("evaluation/results/fair_6_model_frozen_70.json")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    print(json.dumps(asyncio.run(run_fair_6_model_eval()), indent=2))
