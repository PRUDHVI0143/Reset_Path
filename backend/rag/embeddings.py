"""
Embedding service for Reset Path 2.0.
Loads BAAI/bge-small-en-v1.5 (384-dim) via HuggingFace Transformers + PyTorch (CPU),
with batching, L2 normalization, query instruction prefixing, and caching.
Falls back to deterministic hash embeddings ONLY as an explicitly labelled degraded mode.
"""
import hashlib
import math
from typing import Dict, List, Tuple
import numpy as np

from backend.config import get_settings


class EmbeddingService:
    DIM = 384
    BGE_QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

    def __init__(self):
        self.model_name = get_settings().embedding_model
        self._tokenizer = None
        self._model = None
        self._load_attempted = False
        self._cache: Dict[str, List[float]] = {}
        self.mode: str = "uninitialized"

    def _try_load_model(self) -> None:
        if self._load_attempted:
            return
        self._load_attempted = True
        try:
            import torch  # type: ignore
            from transformers import AutoModel, AutoTokenizer  # type: ignore

            try:
                self._tokenizer = AutoTokenizer.from_pretrained(self.model_name, local_files_only=True)
                self._model = AutoModel.from_pretrained(self.model_name, local_files_only=True)
            except Exception:
                self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
                self._model = AutoModel.from_pretrained(self.model_name)
            self._model.eval()
            self._torch = torch
            self.mode = f"neural:{self.model_name}"
        except Exception:
            self._tokenizer = None
            self._model = None
            self.mode = "degraded_hash_fallback"

    def embed_texts(
        self,
        texts: List[str],
        is_query: bool = False,
        allow_download: bool = False,
        batch_size: int = 16,
    ) -> List[List[float]]:
        if not texts:
            return []

        prefixed = [
            f"{self.BGE_QUERY_PREFIX}{t}" if is_query else t
            for t in texts
        ]

        if allow_download:
            self._try_load_model()

        if self._model is not None and self._tokenizer is not None:
            results: List[List[float]] = [None] * len(prefixed)  # type: ignore
            uncached_indices: List[int] = []
            uncached_texts: List[str] = []

            for i, text in enumerate(prefixed):
                key = f"neural:{text}"
                if key in self._cache:
                    results[i] = self._cache[key]
                else:
                    uncached_indices.append(i)
                    uncached_texts.append(text)

            for start in range(0, len(uncached_texts), batch_size):
                batch = uncached_texts[start : start + batch_size]
                batch_idx = uncached_indices[start : start + batch_size]
                encoded = self._tokenizer(
                    batch,
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors="pt",
                )
                with self._torch.no_grad():
                    out = self._model(**encoded)
                    # CLS pooling for BGE models + L2 normalization
                    cls_emb = out.last_hidden_state[:, 0]
                    norm_emb = self._torch.nn.functional.normalize(cls_emb, p=2, dim=1)
                    vecs = norm_emb.cpu().numpy().tolist()

                for idx, text_val, vec in zip(batch_idx, batch, vecs):
                    self._cache[f"neural:{text_val}"] = vec
                    results[idx] = vec
            return results

        if self.mode == "uninitialized":
            self.mode = "degraded_hash_fallback"

        out_vecs: List[List[float]] = []
        for t in texts:
            key = f"hash:{t}"
            if key not in self._cache:
                self._cache[key] = self._deterministic_hash_embedding(t)
            out_vecs.append(self._cache[key])
        return out_vecs

    def _deterministic_hash_embedding(self, text: str) -> List[float]:
        vec = np.zeros(self.DIM, dtype=np.float32)
        tokens = [tok for tok in text.lower().split() if tok]
        for tok in tokens:
            digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
            idx = int.from_bytes(digest[:4], "little") % self.DIM
            sign = 1.0 if (digest[4] & 1) == 0 else -1.0
            vec[idx] += sign
        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec.tolist()


def cosine_similarity(a: List[float], b: List[float]) -> float:
    if not a or not b or len(a) != len(b):
        return 0.0
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return dot / (na * nb)
