"""Hybrid semantic + keyword (TF-IDF/lexical) retriever with user isolation."""
import re
from typing import Dict, List, Optional
from backend.rag.vector_store import UserIsolatedVectorStore


class HybridCodeRetriever:
    def __init__(self, vector_store: Optional[UserIsolatedVectorStore] = None):
        self.vector_store = vector_store or UserIsolatedVectorStore()

    def retrieve(
        self, user_id: str, query: str, top_k: int = 5, repo_name: Optional[str] = None
    ) -> List[Dict]:
        candidates = self.vector_store.get_user_chunks(user_id=user_id, repo_name=repo_name)
        if not candidates:
            return []

        sem_results = self.vector_store.semantic_search(
            user_id=user_id, query=query, top_k=min(len(candidates), top_k * 2), repo_name=repo_name
        )

        q_tokens = set(re.findall(r"[a-z0-9_+#.]+", query.lower()))
        lex_ranked = []
        for item in candidates:
            doc_tokens = set(
                re.findall(
                    r"[a-z0-9_+#.]+",
                    f"{item['file_path']} {item['symbol_name']} {item['chunk_text']}".lower(),
                )
            )
            overlap = len(q_tokens & doc_tokens)
            lex_score = overlap / max(1, len(q_tokens))
            lex_ranked.append((lex_score, item))
        lex_ranked.sort(key=lambda x: x[0], reverse=True)

        # Reciprocal Rank Fusion (RRF)
        rrf_scores: Dict[tuple, float] = {}
        item_map: Dict[tuple, Dict] = {}
        k_rrf = 60.0

        for rank, item in enumerate(sem_results):
            key = (item["repo_name"], item["file_path"], item["symbol_name"], item["start_line"])
            rrf_scores[key] = rrf_scores.get(key, 0.0) + 1.0 / (k_rrf + rank + 1)
            item_map[key] = item

        for rank, (lex_score, item) in enumerate(lex_ranked[: top_k * 2]):
            key = (item["repo_name"], item["file_path"], item["symbol_name"], item["start_line"])
            rrf_scores[key] = rrf_scores.get(key, 0.0) + 1.0 / (k_rrf + rank + 1)
            item_map.setdefault(key, {**item, "semantic_score": 0.0})
            item_map[key]["lexical_score"] = round(lex_score, 4)

        ordered = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
        return [
            {
                k: v
                for k, v in {**item_map[key], "hybrid_score": round(score, 4)}.items()
                if k != "embedding"
            }
            for key, score in ordered
        ]
