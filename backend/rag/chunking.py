"""Function/class-level source-code chunking for RAG."""
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass
class CodeChunk:
    user_id: str
    repo_name: str
    file_path: str
    symbol_name: str
    start_line: int
    end_line: int
    commit_sha: str
    chunk_text: str


def chunk_repository_files(
    user_id: str,
    repo_name: str,
    commit_sha: str,
    files: List[Dict[str, Any]],
    max_chunk_lines: int = 60,
) -> List[CodeChunk]:
    chunks: List[CodeChunk] = []
    for f in files:
        path = f.get("file_path", "")
        content = f.get("content", "")
        if not content.strip():
            continue
        lines = content.splitlines()
        symbols = f.get("symbols") or []

        if symbols:
            for sym in symbols:
                s = max(1, int(sym.get("start_line", 1)))
                e = min(len(lines), max(s, int(sym.get("end_line", s + 20))))
                text = "\n".join(lines[s - 1 : min(e, s + max_chunk_lines - 1)]).strip()
                if text:
                    chunks.append(
                        CodeChunk(
                            user_id=user_id,
                            repo_name=repo_name,
                            file_path=path,
                            symbol_name=sym.get("name", "block"),
                            start_line=s,
                            end_line=min(e, s + max_chunk_lines - 1),
                            commit_sha=commit_sha,
                            chunk_text=text,
                        )
                    )
        else:
            for start in range(0, len(lines), max_chunk_lines):
                slice_lines = lines[start : start + max_chunk_lines]
                text = "\n".join(slice_lines).strip()
                if text:
                    chunks.append(
                        CodeChunk(
                            user_id=user_id,
                            repo_name=repo_name,
                            file_path=path,
                            symbol_name="module",
                            start_line=start + 1,
                            end_line=start + len(slice_lines),
                            commit_sha=commit_sha,
                            chunk_text=text,
                        )
                    )
    return chunks
