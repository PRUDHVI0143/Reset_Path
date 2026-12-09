"""Agent 2: GitHub Code Analyst — retrieves repos, parses AST/source, indexes RAG chunks."""
import asyncio
from typing import Any, Dict, List
from backend.agents.supervisor import emit_stage
from backend.database.database import AsyncSessionLocal
from backend.rag.chunking import chunk_repository_files
from backend.rag.pgvector_sync import persist_chunks_to_db
from backend.rag.retriever import HybridCodeRetriever
from backend.tools.github_tools import GitHubTools, GitHubFetchError
from backend.workflows.state import CareerWorkflowState

_shared_retriever = HybridCodeRetriever()


def get_shared_retriever() -> HybridCodeRetriever:
    return _shared_retriever


async def code_analyst_node(state: CareerWorkflowState) -> Dict[str, Any]:
    stages = emit_stage(state, "github_extraction", "running", f"Fetching public repos for @{state['github_username']}")
    gh = GitHubTools()

    try:
        profile = await gh.fetch_user_and_repos(state["github_username"], max_repos=6)
    except GitHubFetchError as exc:
        stages = emit_stage({**state, "stages": stages}, "github_extraction", "failed", str(exc))
        return {
            "stages": stages,
            "errors": [*list(state.get("errors") or []), str(exc)],
            "github_profile": {"username": state["github_username"], "repos": []},
            "repo_inspections": [],
            "parsed_files_by_repo": {},
            "evidences": [],
            "practices": [],
        }

    stages = emit_stage({**state, "stages": stages}, "github_extraction", "completed", f"Retrieved {len(profile['repos'])} repositories.")
    stages = emit_stage({**state, "stages": stages}, "code_analysis", "running", "Parsing source files, imports, and AST symbols.")

    inspections: List[Dict[str, Any]] = []
    parsed_files_by_repo: Dict[str, Dict[str, int]] = {}
    all_evidences: List[Dict[str, Any]] = []
    all_practices = set()
    user_id = state.get("user_id") or "anonymous"

    inspections_raw = await asyncio.gather(
        *(
            gh.inspect_repository_code(
                username=profile["username"],
                repo_name=repo["name"],
                branch=repo.get("default_branch", "main"),
                max_files=8,
            )
            for repo in profile["repos"][:4]
        ),
        return_exceptions=True,
    )

    for repo, insp in zip(profile["repos"][:4], inspections_raw):
        if isinstance(insp, Exception) or not isinstance(insp, dict):
            continue
        inspections.append(insp)
        parsed_files_by_repo[repo["name"]] = {
            f["file_path"]: f["line_count"] for f in insp.get("files", [])
        }
        all_evidences.extend(insp.get("evidences", []))
        all_practices.update(insp.get("practices", []))

        chunks = chunk_repository_files(
            user_id=user_id,
            repo_name=repo["name"],
            commit_sha=insp.get("commit_sha", ""),
            files=insp.get("files", []),
        )
        await asyncio.to_thread(_shared_retriever.vector_store.embedder._try_load_model)
        await asyncio.to_thread(_shared_retriever.vector_store.index_chunks, user_id, chunks)
        try:
            async with AsyncSessionLocal() as db:
                await persist_chunks_to_db(
                    db=db,
                    user_id=user_id,
                    repo_name=repo["name"],
                    chunks=chunks,
                    embedder=_shared_retriever.vector_store.embedder,
                )
        except Exception:
            pass

    stages = emit_stage(
        {**state, "stages": stages},
        "code_analysis",
        "completed",
        f"Extracted {len(all_evidences)} evidence records across {len(inspections)} repositories.",
    )

    return {
        "stages": stages,
        "github_profile": profile,
        "repo_inspections": inspections,
        "parsed_files_by_repo": parsed_files_by_repo,
        "evidences": all_evidences,
        "practices": sorted(all_practices),
    }
