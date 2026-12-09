"""User-isolated vector store for code chunks (local in-memory/JSON + Supabase pgvector ready)."""
from dataclasses import asdict
from typing import Dict, List, Optional

from backend.rag.chunking import CodeChunk
from backend.rag.embeddings import EmbeddingService, cosine_similarity


class UserIsolatedVectorStore:
    def __init__(self, embedder: Optional[EmbeddingService] = None):
        self.embedder = embedder or EmbeddingService()
        # Keyed by user_id to guarantee strict tenant isolation
        self._store: Dict[str, List[Dict]] = {}

    def index_chunks(self, user_id: str, chunks: List[CodeChunk]) -> int:
        if not chunks:
            return 0
        texts = [f"{c.repo_name} {c.file_path} {c.symbol_name}\n{c.chunk_text}" for c in chunks]
        vectors = self.embedder.embed_texts(texts)

        bucket = self._store.setdefault(user_id, [])
        # Remove stale chunks for same repo_name + file_path + commit_sha replacement
        new_keys = {(c.repo_name, c.file_path, c.symbol_name, c.start_line) for c in chunks}
        bucket = [
            item for item in bucket
            if (item["repo_name"], item["file_path"], item["symbol_name"], item["start_line"]) not in new_keys
        ]
        for chunk, vec in zip(chunks, vectors):
            rec = asdict(chunk)
            rec["embedding"] = vec
            bucket.append(rec)
        self._store[user_id] = bucket
        return len(chunks)

    def get_user_chunks(self, user_id: str, repo_name: Optional[str] = None) -> List[Dict]:
        items = self._store.get(user_id, [])
        if repo_name:
            return [it for it in items if it["repo_name"].lower() == repo_name.lower()]
        return list(items)

    def semantic_search(
        self, user_id: str, query: str, top_k: int = 5, repo_name: Optional[str] = None
    ) -> List[Dict]:
        candidates = self.get_user_chunks(user_id=user_id, repo_name=repo_name)
        if not candidates:
            return []
        q_vec = self.embedder.embed_texts([query], is_query=True)[0]
        scored = []
        for item in candidates:
            sim = cosine_similarity(q_vec, item["embedding"])
            scored.append((sim, item))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [{**item, "semantic_score": round(score, 4)} for score, item in scored[:top_k]]
