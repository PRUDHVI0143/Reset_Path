"""Persistent PostgreSQL pgvector (+ SQLite fallback) chunk storage & retrieval for Reset Path 2.0."""
import asyncio
import json
import re
import uuid
from typing import Dict, List, Optional
from sqlalchemy import delete, text
from sqlalchemy.ext.asyncio import AsyncSession

from backend.models.models import CodeChunkV2
from backend.rag.chunking import CodeChunk
from backend.rag.embeddings import EmbeddingService, cosine_similarity


async def persist_chunks_to_db(
    db: AsyncSession,
    user_id: str,
    repo_name: str,
    chunks: List[CodeChunk],
    embedder: EmbeddingService,
) -> int:
    """Persist repository chunks and 384-dim embeddings to CodeChunkV2 (and pgvector column on PostgreSQL)."""
    if not chunks:
        return 0

    texts = [f"{c.repo_name} {c.file_path} {c.symbol_name}\n{c.chunk_text}" for c in chunks]
    vectors = await asyncio.to_thread(embedder.embed_texts, texts, False, True)

    await db.execute(
        delete(CodeChunkV2).where(
            CodeChunkV2.user_id == user_id,
            CodeChunkV2.repo_name == repo_name,
        )
    )

    is_pg = db.bind is not None and db.bind.dialect.name == "postgresql"
    if is_pg:
        pg_rows = [
            {
                "id": str(uuid.uuid4()),
                "user_id": user_id,
                "repo_name": chunk.repo_name,
                "file_path": chunk.file_path,
                "symbol_name": chunk.symbol_name,
                "start_line": chunk.start_line,
                "end_line": chunk.end_line,
                "commit_sha": chunk.commit_sha,
                "chunk_text": chunk.chunk_text,
                "embedding_json": json.dumps(vec),
                "embedding_vec": "[" + ",".join(f"{float(v):.6f}" for v in vec) + "]",
            }
            for chunk, vec in zip(chunks, vectors)
        ]
        await db.execute(
            text(
                "INSERT INTO code_chunks_v2 "
                "(id, user_id, repo_name, file_path, symbol_name, start_line, end_line, commit_sha, chunk_text, embedding_json, embedding_vec) "
                "VALUES (:id, :user_id, :repo_name, :file_path, :symbol_name, :start_line, :end_line, :commit_sha, :chunk_text, :embedding_json, CAST(:embedding_vec AS vector))"
            ),
            pg_rows,
        )
    else:
        for chunk, vec in zip(chunks, vectors):
            db.add(
                CodeChunkV2(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    repo_name=chunk.repo_name,
                    file_path=chunk.file_path,
                    symbol_name=chunk.symbol_name,
                    start_line=chunk.start_line,
                    end_line=chunk.end_line,
                    commit_sha=chunk.commit_sha,
                    chunk_text=chunk.chunk_text,
                    embedding_json=json.dumps(vec),
                )
            )
    await db.commit()
    return len(chunks)


async def retrieve_chunks_from_db(
    db: AsyncSession,
    user_id: str,
    query: str,
    embedder: EmbeddingService,
    top_k: int = 5,
    repo_name: Optional[str] = None,
) -> List[Dict]:
    """Retrieve user-isolated code chunks using pgvector cosine distance + lexical RRF on PostgreSQL."""
    q_vec = (await asyncio.to_thread(embedder.embed_texts, [query], True, True))[0]
    is_pg = db.bind is not None and db.bind.dialect.name == "postgresql"

    candidates: List[Dict] = []
    if is_pg:
        q_literal = "[" + ",".join(f"{float(v):.6f}" for v in q_vec) + "]"
        sql = (
            "SELECT repo_name, file_path, symbol_name, start_line, end_line, commit_sha, chunk_text, "
            "1 - (embedding_vec <=> CAST(:qvec AS vector)) AS semantic_score "
            "FROM code_chunks_v2 "
            "WHERE user_id = :uid AND embedding_vec IS NOT NULL "
        )
        params: Dict[str, object] = {"qvec": q_literal, "uid": user_id, "lim": max(top_k * 3, 12)}
        if repo_name:
            sql += "AND LOWER(repo_name) = LOWER(:repo_name) "
            params["repo_name"] = repo_name
        sql += "ORDER BY embedding_vec <=> CAST(:qvec AS vector) LIMIT :lim"
        rows = (await db.execute(text(sql), params)).mappings().all()
        for r in rows:
            candidates.append(
                {
                    "repo_name": r["repo_name"],
                    "file_path": r["file_path"],
                    "symbol_name": r["symbol_name"],
                    "start_line": r["start_line"],
                    "end_line": r["end_line"],
                    "commit_sha": r["commit_sha"] or "",
                    "chunk_text": r["chunk_text"],
                    "semantic_score": round(float(r["semantic_score"] or 0.0), 4),
                    "retrieval_backend": "pgvector",
                }
            )
    else:
        from sqlalchemy.future import select

        stmt = select(CodeChunkV2).where(CodeChunkV2.user_id == user_id)
        if repo_name:
            stmt = stmt.where(CodeChunkV2.repo_name.ilike(repo_name))
        rows = (await db.execute(stmt)).scalars().all()
        for r in rows:
            vec = json.loads(r.embedding_json or "[]")
            sim = cosine_similarity(q_vec, vec) if vec else 0.0
            candidates.append(
                {
                    "repo_name": r.repo_name,
                    "file_path": r.file_path,
                    "symbol_name": r.symbol_name,
                    "start_line": r.start_line,
                    "end_line": r.end_line,
                    "commit_sha": r.commit_sha or "",
                    "chunk_text": r.chunk_text,
                    "semantic_score": round(sim, 4),
                    "retrieval_backend": "sqlite",
                }
            )
        candidates.sort(key=lambda x: x["semantic_score"], reverse=True)

    if not candidates:
        return []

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

    rrf_scores: Dict[tuple, float] = {}
    item_map: Dict[tuple, Dict] = {}
    k_rrf = 60.0
    for rank, item in enumerate(candidates):
        key = (item["repo_name"], item["file_path"], item["symbol_name"], item["start_line"])
        rrf_scores[key] = rrf_scores.get(key, 0.0) + 1.0 / (k_rrf + rank + 1)
        item_map[key] = item
    for rank, (lex_score, item) in enumerate(lex_ranked):
        key = (item["repo_name"], item["file_path"], item["symbol_name"], item["start_line"])
        rrf_scores[key] = rrf_scores.get(key, 0.0) + 1.0 / (k_rrf + rank + 1)
        item_map[key]["lexical_score"] = round(lex_score, 4)

    ordered = sorted(rrf_scores.items(), key=lambda x: x[1], reverse=True)[:top_k]
    return [{**item_map[key], "hybrid_score": round(score, 4)} for key, score in ordered]
