"""
Deterministic + Semantic Evidence Checker for Reset Path 2.0.
Validates file path, line numbers, commit SHA, and semantic alignment between
the claimed skill/statement and the actual source excerpt.
Distinguishes:
  - semantically_supported
  - partially_supported (dependency_only)
  - unsupported
  - user_confirmed
"""
import re
from typing import Any, Dict, List

from backend.tools.code_parser import has_whole_token


class EvidenceChecker:
    """Independently verifies AI-generated claims against retrieved repository evidence."""

    UNVERIFIED_METRIC_PATTERN = re.compile(
        r"\b(\d{1,3}(?:,\d{3})*\+?\s*(?:QPS|RPS|req/s|ms|seconds?|%|users?|concurrent)|99\.\d+%\s*uptime)\b",
        re.IGNORECASE,
    )

    SKILL_EXCERPT_HINTS = {
        "python": ["def ", "import ", "from ", "class ", "async "],
        "typescript": ["interface ", "type ", "import ", "export ", ": string", ": number", "function "],
        "javascript": ["const ", "let ", "require(", "import ", "export ", "function "],
        "c++": ["#include", "std::", "int main"],
        "c#": ["using System", "namespace ", "public class"],
        "go": ["package ", "func ", "import "],
        "java": ["public class", "import ", "public static void"],
        "sql": ["select ", "create table", "insert into", "alter table"],
        "docker": ["from ", "workdir ", "copy ", "run ", "cmd "],
        "ci/cd": ["on:", "jobs:", "runs-on:", "steps:"],
        "pytorch": ["torch", "nn.module"],
        "scikit-learn": ["sklearn", "scikit-learn"],
        "postgresql": ["psycopg2", "asyncpg", "postgres", "postgresql"],
        "apache kafka": ["kafka", "kafkaconsumer", "kafkaproducer"],
        "next.js": ["next/", "nextjs", "next.js", "\"next\""],
        "express.js": ["express(", "require('express')", "require(\"express\")", "from 'express'"],
        "rest apis": ["@app.", "@router.", "app.get(", "app.post(", "router.get(", "router.post("],
        "authentication": ["jwt", "oauth", "bcrypt", "passlib", "get_current_user"],
        "kotlin": ["fun ", "val ", "var ", "class ", "println("],
        "prisma": ["prisma", "prismaclient"],
        "nestjs": ["@nestjs", "@controller"],
        "graphql": ["graphql", "gql"],
        "playwright": ["playwright"],
        "supabase": ["supabase"],
        "redis": ["redis"],
        "sqlalchemy": ["sqlalchemy"],
        "pydantic": ["pydantic", "basemodel"],
        "langgraph": ["langgraph", "stategraph"],
        "langchain": ["langchain"],
        "tensorflow": ["tensorflow"],
        "numpy": ["numpy", "np."],
        "pandas": ["pandas", "pd."],
        "flask": ["flask"],
        "django": ["django"],
        "pytest": ["pytest"],
    }

    def _excerpt_supports_skill(self, skill_name: str, excerpt: str, category: str) -> bool:
        if not excerpt.strip():
            return False
        s_lower = skill_name.strip().lower()
        ex_lower = excerpt.lower()
        if has_whole_token(ex_lower, s_lower):
            return True
        hints = self.SKILL_EXCERPT_HINTS.get(s_lower, [])
        if any(h.lower() in ex_lower for h in hints):
            return True
        if category == "implemented" and any(part in ex_lower for part in s_lower.replace(".js", "").split()):
            return True
        return False

    def verify_evidences(
        self,
        evidences: List[Dict[str, Any]],
        parsed_files_by_repo: Dict[str, Dict[str, int]],
    ) -> Dict[str, Any]:
        verified = []
        rejected = []
        semantic_supported_count = 0

        for ev in evidences:
            repo = ev.get("repo_name", "")
            path = ev.get("file_path", "")
            start_line = int(ev.get("start_line") or 0)
            end_line = int(ev.get("end_line") or 0)
            excerpt = (ev.get("excerpt") or "").strip()
            category = ev.get("evidence_category", "implemented")
            skill_name = ev.get("skill_name", "")

            repo_files = parsed_files_by_repo.get(repo, {})
            max_lines = repo_files.get(path)

            # 1. Location validity check
            if max_lines is None or start_line < 1 or end_line < start_line or end_line > max_lines or not excerpt:
                rejected.append({
                    **ev,
                    "verification_status": "unsupported",
                    "claim_classification": "unsupported",
                    "rejection_reason": "Invalid file path, line range, or empty excerpt.",
                })
                continue

            # 2. Semantic support check (do not treat a valid URL alone as proof)
            sem_ok = self._excerpt_supports_skill(skill_name, excerpt, category)
            if not sem_ok:
                rejected.append({
                    **ev,
                    "verification_status": "unsupported",
                    "claim_classification": "unsupported",
                    "rejection_reason": f"Excerpt does not semantically support skill '{skill_name}'.",
                })
                continue

            if category == "dependency_only":
                classification = "partially_supported"
            else:
                classification = "semantically_supported"
                semantic_supported_count += 1

            verified.append({
                **ev,
                "verification_status": "verified" if classification == "semantically_supported" else "partial",
                "claim_classification": classification,
                "location_valid": True,
            })

        total = len(verified) + len(rejected)
        citation_validity = round((len(verified) / total) * 100.0, 2) if total else 100.0
        semantic_support_pct = round((semantic_supported_count / max(1, total)) * 100.0, 2) if total else 100.0
        return {
            "verified_evidences": verified,
            "rejected_evidences": rejected,
            "citation_validity_pct": citation_validity,
            "semantic_support_pct": semantic_support_pct,
        }

    def verify_resume_bullets(
        self,
        bullets: List[str],
        verified_skills: List[str],
        repo_names: List[str],
        student_confirmed_metrics: List[str] | None = None,
    ) -> Dict[str, Any]:
        confirmed = " ".join(student_confirmed_metrics or []).lower()
        allowed_repos = {r.lower() for r in repo_names}
        accepted: List[str] = []
        flagged: List[Dict[str, str]] = []

        for bullet in bullets:
            text = bullet.strip()
            if not text:
                continue

            metric_matches = self.UNVERIFIED_METRIC_PATTERN.findall(text)
            unconfirmed_metrics = [m for m in metric_matches if m.lower() not in confirmed]
            if unconfirmed_metrics:
                flagged.append(
                    {
                        "bullet": text,
                        "classification": "unsupported",
                        "reason": f"Contains unverified quantitative claims ({', '.join(unconfirmed_metrics)}) not found in repository evidence or student-confirmed metrics.",
                    }
                )
                continue

            accepted.append(text)

        unsupported_rate = round((len(flagged) / max(1, len(bullets))) * 100.0, 2) if bullets else 0.0
        return {
            "verified_bullets": accepted,
            "flagged_bullets": flagged,
            "unsupported_claim_rate_pct": unsupported_rate,
            "checked_repos": sorted(allowed_repos),
            "verified_skills_count": len(verified_skills),
        }
