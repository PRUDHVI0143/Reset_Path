"""
Static source-code intelligence & secret redaction for Reset Path 2.0.
Never executes downloaded code. Extracts functions, classes, imports, frameworks,
API routes, DB operations, and testing/CI evidence with exact line numbers.
"""
import ast
import json
import re
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

EXCLUDED_DIRS = {
    "node_modules", ".git", ".venv", "venv", "__pycache__", "dist", "build",
    ".next", "target", "bin", "obj", ".pytest_cache", ".mypy_cache", "coverage",
}

EXCLUDED_EXTENSIONS = {
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".ico", ".svg", ".mp4", ".webm",
    ".pdf", ".zip", ".tar", ".gz", ".exe", ".dll", ".so", ".dylib", ".pyc",
    ".woff", ".woff2", ".ttf", ".lock",
}

SECRET_PATTERNS = [
    re.compile(r"(ghp_[A-Za-z0-9]{20,})"),
    re.compile(r"(github_pat_[A-Za-z0-9_]{20,})"),
    re.compile(r"(AIza[0-9A-Za-z\-_]{20,})"),
    re.compile(r"(sk-[A-Za-z0-9]{20,})"),
    re.compile(r"(gsk_[A-Za-z0-9]{20,})"),
    re.compile(r"(?i)(api[_-]?key|secret[_-]?key|password|token)\s*[:=]\s*['\"][^'\"]{8,}['\"]"),
]

# Skill normalization & detection rules (with whole-token safety for C++, C#, Go, etc.)
SKILL_NORMALIZATION: Dict[str, str] = {
    "fastapi": "FastAPI",
    "django": "Django",
    "flask": "Flask",
    "react": "React",
    "next": "Next.js",
    "nextjs": "Next.js",
    "next.js": "Next.js",
    "vue": "Vue.js",
    "angular": "Angular",
    "express": "Express.js",
    "nestjs": "NestJS",
    "spring": "Spring Boot",
    "pytorch": "PyTorch",
    "torch": "PyTorch",
    "tensorflow": "TensorFlow",
    "sklearn": "Scikit-learn",
    "scikit-learn": "Scikit-learn",
    "langgraph": "LangGraph",
    "langchain": "LangChain",
    "sqlalchemy": "SQLAlchemy",
    "prisma": "Prisma",
    "pydantic": "Pydantic",
    "pandas": "Pandas",
    "numpy": "NumPy",
    "docker": "Docker",
    "kubernetes": "Kubernetes",
    "redis": "Redis",
    "kafka": "Apache Kafka",
    "postgresql": "PostgreSQL",
    "postgres": "PostgreSQL",
    "psycopg2": "PostgreSQL",
    "asyncpg": "PostgreSQL",
    "supabase": "Supabase",
    "pytest": "Pytest",
    "jest": "Jest",
    "playwright": "Playwright",
    "tailwindcss": "Tailwind CSS",
    "graphql": "GraphQL",
    "grpc": "gRPC",
}


def sanitize_and_redact(text: str) -> str:
    """Redact credential-like patterns from untrusted repository content."""
    cleaned = text
    for pattern in SECRET_PATTERNS:
        cleaned = pattern.sub("[REDACTED_SECRET]", cleaned)
    return cleaned


def is_allowed_repo_path(path: str) -> bool:
    parts = [p.lower() for p in path.replace("\\", "/").split("/") if p]
    if any(p in EXCLUDED_DIRS for p in parts):
        return False
    lower = path.lower()
    if any(lower.endswith(ext) for ext in EXCLUDED_EXTENSIONS):
        return False
    if lower.endswith("package-lock.json") or lower.endswith("yarn.lock") or lower.endswith("pnpm-lock.yaml"):
        return False
    return True


def has_whole_token(text: str, token: str) -> bool:
    escaped = re.escape(token.lower())
    pattern = re.compile(rf"(^|[^a-z0-9_+#.]){escaped}([^a-z0-9_+#]|$)", re.IGNORECASE)
    return bool(pattern.search(text))


@dataclass
class ParsedSymbol:
    name: str
    kind: str  # function, class, route, test
    start_line: int
    end_line: int


@dataclass
class SkillEvidenceItem:
    skill_name: str
    repo_name: str
    file_path: str
    start_line: int
    end_line: int
    commit_sha: str
    excerpt: str
    evidence_category: str  # implemented, dependency_only, test, config
    verification_status: str  # verified, partial
    explanation: str
    source_url: str


@dataclass
class ParsedFileResult:
    file_path: str
    language: str
    line_count: int
    symbols: List[ParsedSymbol] = field(default_factory=list)
    imports: List[str] = field(default_factory=list)
    evidences: List[SkillEvidenceItem] = field(default_factory=list)
    practices: List[str] = field(default_factory=list)


def detect_language(file_path: str) -> str:
    lower = file_path.lower()
    if lower.endswith(".py"):
        return "Python"
    if lower.endswith((".ts", ".tsx")):
        return "TypeScript"
    if lower.endswith((".js", ".jsx", ".mjs", ".cjs")):
        return "JavaScript"
    if lower.endswith(".java"):
        return "Java"
    if lower.endswith(".kt"):
        return "Kotlin"
    if lower.endswith((".cpp", ".cc", ".cxx", ".hpp")):
        return "C++"
    if lower.endswith((".c", ".h")):
        return "C"
    if lower.endswith(".cs"):
        return "C#"
    if lower.endswith(".go"):
        return "Go"
    if lower.endswith((".sql",)):
        return "SQL"
    if lower.endswith(("dockerfile", ".dockerfile")):
        return "Docker"
    if lower.endswith((".yml", ".yaml")):
        return "YAML"
    if lower.endswith(".md"):
        return "Markdown"
    if lower.endswith(".json"):
        return "JSON"
    return "Text"


def _make_source_url(username: str, repo_name: str, commit_sha: str, file_path: str, start_line: int, end_line: int) -> str:
    ref = commit_sha or "main"
    return f"https://github.com/{username}/{repo_name}/blob/{ref}/{file_path}#L{start_line}-L{end_line}"


def _extract_excerpt(lines: List[str], start_line: int, end_line: int, max_lines: int = 8) -> str:
    s = max(0, start_line - 1)
    e = min(len(lines), max(s + 1, min(end_line, s + max_lines)))
    return sanitize_and_redact("\n".join(lines[s:e])).strip()


def parse_source_file(
    username: str,
    repo_name: str,
    commit_sha: str,
    file_path: str,
    content: str,
) -> ParsedFileResult:
    language = detect_language(file_path)
    lines = content.splitlines()
    result = ParsedFileResult(
        file_path=file_path,
        language=language,
        line_count=len(lines),
    )
    lower_path = file_path.lower()

    # 1. Dependency manifests (explicitly marked dependency_only)
    if lower_path.endswith("requirements.txt"):
        for idx, raw in enumerate(lines, start=1):
            pkg = re.split(r"[=<>!~;\s\[]", raw.strip())[0].lower()
            if not pkg or pkg.startswith("#"):
                continue
            skill = SKILL_NORMALIZATION.get(pkg)
            if skill:
                result.evidences.append(
                    SkillEvidenceItem(
                        skill_name=skill,
                        repo_name=repo_name,
                        file_path=file_path,
                        start_line=idx,
                        end_line=idx,
                        commit_sha=commit_sha,
                        excerpt=sanitize_and_redact(raw.strip()),
                        evidence_category="dependency_only",
                        verification_status="partial",
                        explanation=f"{skill} listed as a Python dependency in {file_path}.",
                        source_url=_make_source_url(username, repo_name, commit_sha, file_path, idx, idx),
                    )
                )
        return result

    if lower_path.endswith("package.json"):
        try:
            pkg_json = json.loads(content)
            deps = {**pkg_json.get("dependencies", {}), **pkg_json.get("devDependencies", {})}
            for dep_name in deps.keys():
                norm = SKILL_NORMALIZATION.get(dep_name.lower().lstrip("@").split("/")[0])
                if norm:
                    line_idx = next((i + 1 for i, l in enumerate(lines) if dep_name in l), 1)
                    result.evidences.append(
                        SkillEvidenceItem(
                            skill_name=norm,
                            repo_name=repo_name,
                            file_path=file_path,
                            start_line=line_idx,
                            end_line=line_idx,
                            commit_sha=commit_sha,
                            excerpt=_extract_excerpt(lines, line_idx, line_idx, 1),
                            evidence_category="dependency_only",
                            verification_status="partial",
                            explanation=f"{norm} declared in {file_path}.",
                            source_url=_make_source_url(username, repo_name, commit_sha, file_path, line_idx, line_idx),
                        )
                    )
        except Exception:
            pass
        return result

    # 2. CI/CD & Containerization config
    if "dockerfile" in lower_path:
        result.practices.append("Containerization (Docker)")
        result.evidences.append(
            SkillEvidenceItem(
                skill_name="Docker",
                repo_name=repo_name,
                file_path=file_path,
                start_line=1,
                end_line=min(len(lines), 10),
                commit_sha=commit_sha,
                excerpt=_extract_excerpt(lines, 1, min(len(lines), 8)),
                evidence_category="config",
                verification_status="verified",
                explanation=f"Container build defined in {file_path}.",
                source_url=_make_source_url(username, repo_name, commit_sha, file_path, 1, min(len(lines), 8)),
            )
        )
        return result

    if ".github/workflows/" in lower_path:
        result.practices.append("CI/CD (GitHub Actions)")
        result.evidences.append(
            SkillEvidenceItem(
                skill_name="CI/CD",
                repo_name=repo_name,
                file_path=file_path,
                start_line=1,
                end_line=min(len(lines), 12),
                commit_sha=commit_sha,
                excerpt=_extract_excerpt(lines, 1, min(len(lines), 8)),
                evidence_category="config",
                verification_status="verified",
                explanation=f"Automated workflow configured in {file_path}.",
                source_url=_make_source_url(username, repo_name, commit_sha, file_path, 1, min(len(lines), 8)),
            )
        )
        return result

    # 3. Python AST parsing
    if language == "Python":
        try:
            tree = ast.parse(content)
            for node in ast.walk(tree):
                if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                    end_ln = getattr(node, "end_lineno", node.lineno) or node.lineno
                    kind = "test" if node.name.startswith("test_") or "test" in lower_path else "function"
                    result.symbols.append(ParsedSymbol(node.name, kind, node.lineno, end_ln))
                    if kind == "test":
                        result.practices.append("Automated Testing (Python)")
                elif isinstance(node, ast.ClassDef):
                    end_ln = getattr(node, "end_lineno", node.lineno) or node.lineno
                    result.symbols.append(ParsedSymbol(node.name, "class", node.lineno, end_ln))
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        top = alias.name.split(".")[0].lower()
                        result.imports.append(alias.name)
                        skill = SKILL_NORMALIZATION.get(top)
                        if skill:
                            result.evidences.append(
                                SkillEvidenceItem(
                                    skill_name=skill,
                                    repo_name=repo_name,
                                    file_path=file_path,
                                    start_line=node.lineno,
                                    end_line=node.lineno,
                                    commit_sha=commit_sha,
                                    excerpt=_extract_excerpt(lines, node.lineno, node.lineno, 1),
                                    evidence_category="implemented",
                                    verification_status="verified",
                                    explanation=f"{skill} imported and used in {file_path}.",
                                    source_url=_make_source_url(username, repo_name, commit_sha, file_path, node.lineno, node.lineno),
                                )
                            )
                elif isinstance(node, ast.ImportFrom) and node.module:
                    top = node.module.split(".")[0].lower()
                    result.imports.append(node.module)
                    skill = SKILL_NORMALIZATION.get(top)
                    if skill:
                        result.evidences.append(
                            SkillEvidenceItem(
                                skill_name=skill,
                                repo_name=repo_name,
                                file_path=file_path,
                                start_line=node.lineno,
                                end_line=node.lineno,
                                commit_sha=commit_sha,
                                excerpt=_extract_excerpt(lines, node.lineno, node.lineno, 1),
                                evidence_category="implemented",
                                verification_status="verified",
                                explanation=f"{skill} imported from `{node.module}` in {file_path}.",
                                source_url=_make_source_url(username, repo_name, commit_sha, file_path, node.lineno, node.lineno),
                            )
                        )
        except SyntaxError:
            pass

    # 4. JS/TS/Java/C++/Go/C# structural regex parsing
    else:
        for idx, line in enumerate(lines, start=1):
            stripped = line.strip()
            fn_match = re.match(r"^(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_][A-Za-z0-9_]*)", stripped)
            cls_match = re.match(r"^(?:export\s+)?(?:public\s+|private\s+)?class\s+([A-Za-z_][A-Za-z0-9_]*)", stripped)
            if fn_match:
                result.symbols.append(ParsedSymbol(fn_match.group(1), "function", idx, min(len(lines), idx + 15)))
            elif cls_match:
                result.symbols.append(ParsedSymbol(cls_match.group(1), "class", idx, min(len(lines), idx + 25)))

            if "test" in lower_path and re.search(r"\b(describe|it|test|@Test|TEST)\b", stripped):
                result.practices.append(f"Automated Testing ({language})")

            imp_match = re.search(r"(?:from\s+['\"]([^'\"]+)['\"]|require\(['\"]([^'\"]+)['\"]\)|#include\s+[<\"]([^>\"]+)[>\"])", stripped)
            if imp_match:
                mod = next((g for g in imp_match.groups() if g), "")
                if mod:
                    result.imports.append(mod)
                    base_mod = mod.lstrip("@").split("/")[0].lower()
                    skill = SKILL_NORMALIZATION.get(base_mod)
                    if skill:
                        result.evidences.append(
                            SkillEvidenceItem(
                                skill_name=skill,
                                repo_name=repo_name,
                                file_path=file_path,
                                start_line=idx,
                                end_line=idx,
                                commit_sha=commit_sha,
                                excerpt=_extract_excerpt(lines, idx, idx, 1),
                                evidence_category="implemented",
                                verification_status="verified",
                                explanation=f"{skill} imported in {file_path}.",
                                source_url=_make_source_url(username, repo_name, commit_sha, file_path, idx, idx),
                            )
                        )

    # 5. Language-level and contextual pattern evidence for actual source files
    if language in {"Python", "TypeScript", "JavaScript", "Java", "Kotlin", "C++", "C", "C#", "Go", "SQL"} and len(lines) >= 1:
        end_ln = min(len(lines), 8)
        result.evidences.append(
            SkillEvidenceItem(
                skill_name=language,
                repo_name=repo_name,
                file_path=file_path,
                start_line=1,
                end_line=end_ln,
                commit_sha=commit_sha,
                excerpt=_extract_excerpt(lines, 1, end_ln),
                evidence_category="test" if "test" in lower_path else "implemented",
                verification_status="verified",
                explanation=f"{language} implementation in {file_path} ({len(lines)} lines).",
                source_url=_make_source_url(username, repo_name, commit_sha, file_path, 1, end_ln),
            )
        )

    # 6. Context-aware architectural & domain pattern detection (REST APIs, Auth, DB, Cloud)
    joined_lower = content.lower()
    contextual_rules = [
        ("REST APIs", r"@(?:app|router)\.(?:get|post|put|delete|patch)\(|app\.(?:get|post|put|delete)\("),
        ("Authentication", r"\b(?:jwt|oauth|bcrypt|passlib|get_current_user)\b"),
        ("SQL", r"\b(?:SELECT\s+.+\s+FROM|CREATE\s+TABLE|INSERT\s+INTO)\b"),
    ]
    for skill_label, pat in contextual_rules:
        m = re.search(pat, content, re.IGNORECASE)
        if m and not any(e.skill_name == skill_label for e in result.evidences):
            line_no = content[: m.start()].count("\n") + 1
            result.evidences.append(
                SkillEvidenceItem(
                    skill_name=skill_label,
                    repo_name=repo_name,
                    file_path=file_path,
                    start_line=line_no,
                    end_line=line_no,
                    commit_sha=commit_sha,
                    excerpt=_extract_excerpt(lines, line_no, line_no, 1),
                    evidence_category="implemented",
                    verification_status="verified",
                    explanation=f"Contextual {skill_label} implementation detected in {file_path}.",
                    source_url=_make_source_url(username, repo_name, commit_sha, file_path, line_no, line_no),
                )
            )

    return result
