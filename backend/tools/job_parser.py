"""
Job Description intelligence parser for Reset Path 2.0.
Extracts required skills, preferred skills, responsibilities, and preserves
source text references without inventing company requirements.
"""
import re
from typing import Dict, List
from backend.tools.code_parser import has_whole_token

KNOWN_TECH_TERMS: Dict[str, List[str]] = {
    "Python": ["python"],
    "TypeScript": ["typescript"],
    "JavaScript": ["javascript", "ecmascript"],
    "Java": ["java"],
    "C++": ["c++", "cpp"],
    "C#": ["c#", "csharp", ".net"],
    "Go": ["go", "golang"],
    "FastAPI": ["fastapi"],
    "Django": ["django"],
    "Flask": ["flask"],
    "React": ["react", "react.js", "reactjs"],
    "Next.js": ["next.js", "nextjs"],
    "Node.js": ["node.js", "nodejs"],
    "PostgreSQL": ["postgresql", "postgres"],
    "SQL": ["sql"],
    "Supabase": ["supabase"],
    "Redis": ["redis"],
    "Apache Kafka": ["kafka"],
    "Docker": ["docker"],
    "Kubernetes": ["kubernetes", "k8s"],
    "AWS": ["aws", "amazon web services"],
    "PyTorch": ["pytorch"],
    "TensorFlow": ["tensorflow"],
    "Scikit-learn": ["scikit-learn", "sklearn"],
    "LangGraph": ["langgraph"],
    "LangChain": ["langchain"],
    "CI/CD": ["ci/cd", "github actions", "jenkins"],
    "Pytest": ["pytest"],
    "System Design": ["system design", "distributed systems", "microservices"],
    "REST APIs": ["rest api", "restful"],
    "GraphQL": ["graphql"],
}


ROLE_BASELINE_SKILLS: Dict[str, Dict[str, List[str]]] = {
    "full stack": {
        "required": ["TypeScript", "JavaScript", "React", "Next.js", "Python", "SQL", "REST APIs"],
        "preferred": ["Docker", "PostgreSQL", "Redis", "CI/CD"],
    },
    "backend": {
        "required": ["Python", "SQL", "PostgreSQL", "REST APIs", "System Design", "Docker"],
        "preferred": ["Redis", "Apache Kafka", "Kubernetes", "CI/CD", "Pytest"],
    },
    "frontend": {
        "required": ["TypeScript", "JavaScript", "React", "Next.js", "REST APIs"],
        "preferred": ["Playwright", "CI/CD", "GraphQL"],
    },
    "ai": {
        "required": ["Python", "PyTorch", "Scikit-learn", "FastAPI", "SQL"],
        "preferred": ["LangGraph", "LangChain", "Docker", "PostgreSQL"],
    },
    "devops": {
        "required": ["Docker", "Kubernetes", "CI/CD", "Python", "AWS"],
        "preferred": ["PostgreSQL", "Redis", "Go"],
    },
    "default": {
        "required": ["Python", "TypeScript", "JavaScript", "SQL", "REST APIs", "System Design"],
        "preferred": ["Docker", "PostgreSQL", "CI/CD", "Pytest"],
    },
}


def _match_role_baseline(job_role: str) -> Dict[str, List[str]]:
    role_lower = (job_role or "").lower()
    for key, spec in ROLE_BASELINE_SKILLS.items():
        if key != "default" and key in role_lower:
            return spec
    return ROLE_BASELINE_SKILLS["default"]


def parse_job_description(raw_text: str, company_name: str = "", job_role: str = "") -> Dict:
    """Parse actual job description text into structured requirements with source quotes."""
    text = (raw_text or "").strip()
    if not text:
        baseline = _match_role_baseline(job_role)
        return {
            "company_name": company_name,
            "job_role": job_role,
            "has_job_description": False,
            "requirement_source": "role_baseline",
            "required_skills": baseline["required"],
            "preferred_skills": baseline["preferred"],
            "responsibilities": [],
            "source_references": {
                s: f"Role baseline benchmark for {job_role or 'Software Engineer'} (no JD pasted)."
                for s in baseline["required"] + baseline["preferred"]
            },
            "limitations": [
                "No job description text was provided; using standard role-baseline skills instead of a specific posting."
            ],
        }

    sentences = [s.strip() for s in re.split(r"[\n.;]+", text) if s.strip()]
    preferred_markers = ("preferred", "nice to have", "bonus", "plus", "optional", "good to have")

    required_skills: List[str] = []
    preferred_skills: List[str] = []
    source_references: Dict[str, str] = {}

    for sentence in sentences:
        is_preferred = any(m in sentence.lower() for m in preferred_markers)
        for canonical, aliases in KNOWN_TECH_TERMS.items():
            if any(has_whole_token(sentence, alias) for alias in aliases):
                source_references.setdefault(canonical, sentence[:240])
                if is_preferred:
                    if canonical not in preferred_skills and canonical not in required_skills:
                        preferred_skills.append(canonical)
                else:
                    if canonical not in required_skills:
                        required_skills.append(canonical)
                        if canonical in preferred_skills:
                            preferred_skills.remove(canonical)

    responsibilities = [
        s for s in sentences
        if any(v in s.lower() for v in ("build", "design", "develop", "implement", "architect", "maintain", "collaborate", "optimize"))
    ][:8]

    return {
        "company_name": company_name,
        "job_role": job_role,
        "has_job_description": True,
        "required_skills": required_skills,
        "preferred_skills": preferred_skills,
        "responsibilities": responsibilities,
        "source_references": source_references,
        "limitations": [] if required_skills else ["No recognized technical skill keywords were found in the provided job description."],
    }
