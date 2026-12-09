"""
Read-only GitHub REST API v3 intelligence client for Reset Path 2.0.
Never fabricates repositories, stars, or followers. Returns explicit error
details when GitHub is unreachable or rate-limited.
"""
import asyncio
import base64
import logging
import re
from typing import Any, Dict, List, Optional
import httpx

from backend.config import get_settings
from backend.tools.code_parser import is_allowed_repo_path, parse_source_file, sanitize_and_redact

logger = logging.getLogger("resetpath.github")

PRIORITY_FILE_PATTERNS = (
    "readme", "requirements.txt", "package.json", "pyproject.toml",
    "dockerfile", ".github/workflows/", "schema.sql",
)
CODE_EXTENSIONS = (".py", ".ts", ".tsx", ".js", ".jsx", ".java", ".kt", ".cpp", ".cc", ".c", ".cs", ".go", ".sql")


class GitHubFetchError(RuntimeError):
    """Raised when GitHub profile or repository data cannot be retrieved."""


def clean_github_username(raw: str) -> str:
    clean = raw.strip()
    clean = re.sub(r"^https?://", "", clean, flags=re.IGNORECASE)
    clean = re.sub(r"^github\.com/", "", clean, flags=re.IGNORECASE)
    clean = clean.split("?")[0].split("#")[0].strip("/").replace("@", "")
    parts = [p for p in clean.split("/") if p]
    return parts[0] if parts else raw.strip()


class GitHubTools:
    API_BASE = "https://api.github.com"

    def __init__(self, token: Optional[str] = None):
        settings = get_settings()
        self.token = (token or settings.github_token or "").strip()

    def _headers(self) -> Dict[str, str]:
        headers = {
            "User-Agent": "ResetPath-2.0",
            "Accept": "application/vnd.github.v3+json",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    async def fetch_user_and_repos(self, raw_username: str, max_repos: int = 8) -> Dict[str, Any]:
        username = clean_github_username(raw_username)
        if not username:
            raise GitHubFetchError("GitHub username cannot be empty.")

        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            user_resp = await client.get(f"{self.API_BASE}/users/{username}", headers=self._headers())
            if user_resp.status_code == 404:
                raise GitHubFetchError(f"GitHub user '{username}' was not found.")
            if user_resp.status_code == 403:
                raise GitHubFetchError(
                    "GitHub API rate limit exceeded. Configure GITHUB_TOKEN in .env for higher limits."
                )
            user_resp.raise_for_status()
            user_data = user_resp.json()

            repos_resp = await client.get(
                f"{self.API_BASE}/users/{username}/repos",
                headers=self._headers(),
                params={"sort": "pushed", "per_page": min(30, max_repos * 2), "type": "owner"},
            )
            repos_resp.raise_for_status()
            repos_raw = repos_resp.json()

        repos = []
        for r in repos_raw[:max_repos]:
            if r.get("fork"):
                continue
            repos.append(
                {
                    "name": r["name"],
                    "description": r.get("description") or "",
                    "language": r.get("language") or "",
                    "stars": int(r.get("stargazers_count") or 0),
                    "default_branch": r.get("default_branch") or "main",
                    "url": r.get("html_url") or f"https://github.com/{username}/{r['name']}",
                    "pushed_at": r.get("pushed_at"),
                }
            )

        return {
            "username": user_data.get("login", username),
            "name": user_data.get("name") or username,
            "avatar_url": user_data.get("avatar_url") or "",
            "bio": user_data.get("bio") or "",
            "public_repos": int(user_data.get("public_repos") or len(repos)),
            "followers": int(user_data.get("followers") or 0),
            "repos": repos,
        }

    async def inspect_repository_code(
        self,
        username: str,
        repo_name: str,
        branch: str = "main",
        max_files: int = 12,
    ) -> Dict[str, Any]:
        """Fetch commit SHA, file tree, and parse key source files without executing code."""
        async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
            branch_resp = await client.get(
                f"{self.API_BASE}/repos/{username}/{repo_name}/branches/{branch}",
                headers=self._headers(),
            )
            if branch_resp.status_code != 200:
                return {"repo_name": repo_name, "commit_sha": "", "files": [], "evidences": [], "practices": []}

            commit_sha = branch_resp.json().get("commit", {}).get("sha", "")
            tree_resp = await client.get(
                f"{self.API_BASE}/repos/{username}/{repo_name}/git/trees/{commit_sha}",
                headers=self._headers(),
                params={"recursive": "1"},
            )
            if tree_resp.status_code != 200:
                return {"repo_name": repo_name, "commit_sha": commit_sha, "files": [], "evidences": [], "practices": []}

            tree_items = [
                item for item in tree_resp.json().get("tree", [])
                if item.get("type") == "blob"
                and int(item.get("size") or 0) <= 120_000
                and is_allowed_repo_path(item.get("path", ""))
            ]

            def _priority(item: dict) -> tuple:
                p = item["path"].lower()
                is_prio = any(pat in p for pat in PRIORITY_FILE_PATTERNS)
                is_code = p.endswith(CODE_EXTENSIONS)
                return (0 if is_prio else (1 if is_code else 2), len(p))

            selected = [
                item for item in sorted(tree_items, key=_priority)[:max_files]
                if any(pat in item["path"].lower() for pat in PRIORITY_FILE_PATTERNS)
                or item["path"].lower().endswith(CODE_EXTENSIONS)
            ]

            async def _fetch_file(item: dict):
                path = item["path"]
                content_resp = await client.get(
                    f"{self.API_BASE}/repos/{username}/{repo_name}/contents/{path}",
                    headers=self._headers(),
                    params={"ref": commit_sha},
                )
                if content_resp.status_code != 200:
                    return None
                raw_b64 = content_resp.json().get("content", "")
                if not raw_b64:
                    return None
                try:
                    decoded = base64.b64decode(raw_b64).decode("utf-8", errors="ignore")
                except Exception:
                    return None
                return path, decoded

            fetched = await asyncio.gather(*(_fetch_file(it) for it in selected), return_exceptions=True)

            parsed_files = []
            evidences = []
            practices = set()

            for res in fetched:
                if not res or isinstance(res, Exception):
                    continue
                path, decoded = res
                parsed = parse_source_file(
                    username=username,
                    repo_name=repo_name,
                    commit_sha=commit_sha,
                    file_path=path,
                    content=decoded,
                )
                parsed_files.append(
                    {
                        "file_path": path,
                        "language": parsed.language,
                        "line_count": parsed.line_count,
                        "content": sanitize_and_redact(decoded[:8000]),
                        "symbols": [s.__dict__ for s in parsed.symbols],
                        "imports": parsed.imports,
                    }
                )
                for ev in parsed.evidences:
                    evidences.append(ev.__dict__)
                for pr in parsed.practices:
                    practices.add(pr)

            return {
                "repo_name": repo_name,
                "commit_sha": commit_sha,
                "files": parsed_files,
                "evidences": evidences,
                "practices": sorted(practices),
            }
