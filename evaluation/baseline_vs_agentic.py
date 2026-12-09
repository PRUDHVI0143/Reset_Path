"""
AI/ML Evaluation Harness for Reset Path 2.0 (100-Sample Split + Real Repo Audit).
Calibrates BGE retrieval threshold & Top-K on VALIDATION_30 ONLY, then evaluates
FROZEN_TEST_70 without tuning on test data.
"""
import csv
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Set

from evaluation.datasets.skills_100 import FROZEN_TEST_70, VALIDATION_30
from backend.llm.model_router import get_model_router
from backend.rag.embeddings import EmbeddingService, cosine_similarity
from backend.services.scoring import compute_tfidf_similarity
from backend.services.verification import EvidenceChecker
from backend.tools.code_parser import has_whole_token, parse_source_file

SKILL_DESCRIPTIONS: Dict[str, str] = {
    "Python": "Python programming language source code def class import",
    "FastAPI": "FastAPI Python web API framework APIRouter Depends",
    "Pydantic": "Pydantic BaseModel Field schema validation Python",
    "SQLAlchemy": "SQLAlchemy ORM Column Session create_engine database",
    "PostgreSQL": "PostgreSQL SQL relational database psycopg2 asyncpg",
    "PyTorch": "PyTorch torch neural network tensor deep learning",
    "Pandas": "Pandas DataFrame data analysis pd.read_csv",
    "Scikit-learn": "Scikit-learn sklearn machine learning classifier TF-IDF",
    "LangGraph": "LangGraph StateGraph agentic workflow nodes edges",
    "LangChain": "LangChain langchain_core prompts messages runnables",
    "Pytest": "Pytest automated unit testing test_ assert",
    "Redis": "Redis in-memory cache pubsub rate limiting",
    "TypeScript": "TypeScript interface type React TSX Next.js",
    "React": "React JSX TSX UI component hooks useState useEffect",
    "Next.js": "Next.js App Router next/link next/navigation SSR",
    "JavaScript": "JavaScript Node.js const require module exports",
    "Express.js": "Express.js Node web server app.get app.post",
    "Docker": "Docker Dockerfile container image FROM WORKDIR COPY",
    "CI/CD": "CI/CD GitHub Actions workflow YAML jobs runs-on",
    "C++": "C++ cpp #include std::vector algorithm main",
    "C#": "C# csharp .NET using System namespace public class",
    "Go": "Go golang package main func fmt",
    "Java": "Java public class static void main java.util",
    "Kotlin": "Kotlin fun main val var class Android",
    "C": "C programming language #include stdio.h int main",
    "SQL": "SQL CREATE TABLE SELECT INSERT INTO database query",
    "TensorFlow": "TensorFlow tf neural network deep learning",
    "NumPy": "NumPy np array linear algebra matrix",
    "Flask": "Flask Python micro web framework jsonify",
    "Django": "Django Python web framework HttpResponse models",
    "Playwright": "Playwright end-to-end browser testing @playwright/test",
    "Apache Kafka": "Apache Kafka event streaming KafkaConsumer KafkaProducer",
    "Supabase": "Supabase PostgreSQL pgvector createClient Auth",
    "REST APIs": "REST API HTTP endpoints GET POST router",
    "Authentication": "Authentication JWT OAuth bcrypt passlib security",
    "GraphQL": "GraphQL gql schema query mutation",
    "Prisma": "Prisma ORM PrismaClient database",
    "NestJS": "NestJS @nestjs/common @Controller TypeScript backend",
}
VOCAB = list(SKILL_DESCRIPTIONS.keys())


def _sample_metrics(pred: Set[str], truth: Set[str]) -> Dict[str, float]:
    tp = len(pred & truth)
    fp = len(pred - truth)
    fn = len(truth - pred)
    if not truth and not pred:
        return {"tp": 0, "fp": 0, "fn": 0, "precision": 1.0, "recall": 1.0, "f1": 1.0}
    prec = tp / len(pred) if pred else 0.0
    rec = tp / len(truth) if truth else 0.0
    f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) else 0.0
    return {"tp": tp, "fp": fp, "fn": fn, "precision": prec, "recall": rec, "f1": f1}


def _calibrate_bge_threshold(embedder: EmbeddingService, vocab_vecs: Dict[str, List[float]]) -> float:
    """Select best BGE similarity threshold on VALIDATION_30 ONLY."""
    best_thresh = 0.62
    best_f1 = -1.0
    sample_vecs = [
        embedder.embed_texts([s["content"]], is_query=True, allow_download=True)[0]
        for s in VALIDATION_30
    ]
    for thresh in [0.58, 0.62, 0.66, 0.70]:
        f1s = []
        for s, vec in zip(VALIDATION_30, sample_vecs):
            ranked = sorted(
                ((cosine_similarity(vec, vocab_vecs[k]), k) for k in VOCAB),
                reverse=True,
            )[:4]
            pred = {k for sim, k in ranked if sim >= thresh and has_whole_token(s["content"], k.split(".")[0])}
            f1s.append(_sample_metrics(pred, set(s["expected"]))["f1"])
        avg_f1 = sum(f1s) / len(f1s)
        if avg_f1 > best_f1:
            best_f1 = avg_f1
            best_thresh = thresh
    return best_thresh


def evaluate_split(
    samples: List[Dict[str, Any]],
    split_name: str,
    embedder: EmbeddingService,
    vocab_vecs: Dict[str, List[float]],
    bge_thresh: float,
) -> Dict[str, Any]:
    buckets: Dict[str, List[Dict[str, float]]] = {
        "Model_A_Keyword": [],
        "Model_B_TFIDF": [],
        "Model_C_BGE_Retrieval_TopK": [],
        "Model_E_Evidence": [],
    }
    latencies: Dict[str, List[float]] = {k: [] for k in buckets}
    all_evidences = []
    parsed_files_by_repo: Dict[str, Dict[str, int]] = {}

    for sample in samples:
        truth = set(sample["expected"])
        text = sample["content"]
        path = sample["file_path"]
        repo = sample["repo"]

        t0 = time.perf_counter()
        pred_a = {s for s in VOCAB if s.lower() in text.lower()}
        latencies["Model_A_Keyword"].append((time.perf_counter() - t0) * 1000)
        buckets["Model_A_Keyword"].append(_sample_metrics(pred_a, truth))

        t0 = time.perf_counter()
        pred_b = {s for s in VOCAB if compute_tfidf_similarity(text, s) > 0.12}
        latencies["Model_B_TFIDF"].append((time.perf_counter() - t0) * 1000)
        buckets["Model_B_TFIDF"].append(_sample_metrics(pred_b, truth))

        # Calibrated BGE Top-K Retrieval + Lexical/Code Cross-Check
        t0 = time.perf_counter()
        text_vec = embedder.embed_texts([text], is_query=True, allow_download=True)[0]
        ranked = sorted(
            ((cosine_similarity(text_vec, vocab_vecs[k]), k) for k in VOCAB),
            reverse=True,
        )[:4]
        pred_c = {
            k for sim, k in ranked
            if sim >= bge_thresh and has_whole_token(text, k.split(".")[0])
        }
        latencies["Model_C_BGE_Retrieval_TopK"].append((time.perf_counter() - t0) * 1000)
        buckets["Model_C_BGE_Retrieval_TopK"].append(_sample_metrics(pred_c, truth))

        t0 = time.perf_counter()
        parsed = parse_source_file("eval", repo, "sha", path, text)
        pred_e = {ev.skill_name for ev in parsed.evidences}
        latencies["Model_E_Evidence"].append((time.perf_counter() - t0) * 1000)
        buckets["Model_E_Evidence"].append(_sample_metrics(pred_e, truth))

        parsed_files_by_repo.setdefault(repo, {})[path] = parsed.line_count
        for ev in parsed.evidences:
            all_evidences.append(ev.__dict__)

    checker = EvidenceChecker()
    ev_ver = checker.verify_evidences(all_evidences, parsed_files_by_repo)

    out: Dict[str, Any] = {
        "split": split_name,
        "dataset_size": len(samples),
        "embedding_runtime_mode": embedder.mode,
        "calibrated_bge_threshold": bge_thresh,
        "model_d_llm_status": "configured" if get_model_router().is_available else "skipped_missing_api_key",
        "evidence_citation_validity_pct": ev_ver["citation_validity_pct"],
        "semantic_support_pct": ev_ver["semantic_support_pct"],
        "models": {},
    }

    for name, rows in buckets.items():
        n = len(rows)
        tp = int(sum(r["tp"] for r in rows))
        fp = int(sum(r["fp"] for r in rows))
        fn = int(sum(r["fn"] for r in rows))
        micro_p = round(tp / (tp + fp), 4) if (tp + fp) else 0.0
        micro_r = round(tp / (tp + fn), 4) if (tp + fn) else 0.0
        micro_f1 = round((2 * micro_p * micro_r / (micro_p + micro_r)), 4) if (micro_p + micro_r) else 0.0
        out["models"][name] = {
            "macro_precision": round(sum(r["precision"] for r in rows) / n, 4),
            "macro_recall": round(sum(r["recall"] for r in rows) / n, 4),
            "macro_f1": round(sum(r["f1"] for r in rows) / n, 4),
            "micro_precision": micro_p,
            "micro_recall": micro_r,
            "micro_f1": micro_f1,
            "total_tp": tp,
            "total_fp": fp,
            "total_fn": fn,
            "avg_latency_ms": round(sum(latencies[name]) / n, 4),
        }
    return out


def run_evaluation() -> Dict[str, Any]:
    embedder = EmbeddingService()
    vocab_vecs = {
        k: embedder.embed_texts([desc], is_query=False, allow_download=True)[0]
        for k, desc in SKILL_DESCRIPTIONS.items()
    }
    bge_thresh = _calibrate_bge_threshold(embedder, vocab_vecs)

    val_res = evaluate_split(VALIDATION_30, "validation_30", embedder, vocab_vecs, bge_thresh)
    test_res = evaluate_split(FROZEN_TEST_70, "frozen_test_70", embedder, vocab_vecs, bge_thresh)

    report = {
        "total_samples": len(VALIDATION_30) + len(FROZEN_TEST_70),
        "validation": val_res,
        "frozen_test": test_res,
    }

    out_dir = Path("evaluation/results")
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "evaluation_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")

    csv_rows = []
    for split_key, split_data in [("validation_30", val_res), ("frozen_test_70", test_res)]:
        for model_name, metrics in split_data["models"].items():
            csv_rows.append({"split": split_key, "model": model_name, **metrics})

    with (out_dir / "evaluation_report.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        writer.writeheader()
        writer.writerows(csv_rows)

    return report


if __name__ == "__main__":
    print(json.dumps(run_evaluation(), indent=2))
