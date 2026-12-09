"""Agent 5: AI Resume Agent — generates truthful, evidence-grounded resumes."""
from typing import Any, Dict, List
from backend.agents.supervisor import emit_stage
from backend.llm.model_router import get_model_router, LLMNotConfiguredError, LLMProviderError
from backend.workflows.state import CareerWorkflowState


async def resume_agent_node(state: CareerWorkflowState) -> Dict[str, Any]:
    stages = emit_stage(state, "resume_generation", "running", "Building evidence-backed resume bullets.")
    profile = state.get("github_profile") or {}
    alignment = state.get("alignment") or {}
    evidences = state.get("evidences") or []
    repos = profile.get("repos") or []
    verified_skills = alignment.get("verified_skills") or []

    # Group evidence by repo
    repo_skills: Dict[str, List[str]] = {}
    for ev in evidences:
        if ev.get("evidence_category") in {"implemented", "test", "config"}:
            repo_skills.setdefault(ev["repo_name"], [])
            if ev["skill_name"] not in repo_skills[ev["repo_name"]]:
                repo_skills[ev["repo_name"]].append(ev["skill_name"])

    bullets: List[str] = []
    for repo in repos[:4]:
        r_name = repo["name"]
        skills_used = ", ".join(repo_skills.get(r_name, [])[:5]) or (repo.get("language") or "software engineering")
        desc = (repo.get("description") or "").strip()
        if desc:
            bullets.append(f"Built {r_name} ({skills_used}) — {desc}")
        else:
            bullets.append(f"Implemented {r_name} using {skills_used} as evidenced in public repository source files.")

    generation_mode = "deterministic_evidence_only"
    tokens_used = int(state.get("tokens_used") or 0)
    router = get_model_router()

    if router.is_available and bullets and int(state.get("retry_count") or 0) == 0:
        try:
            prompt = (
                f"Target Role: {state.get('job_role', '')} at {state.get('company_name', '')}\n"
                f"Verified Skills: {', '.join(verified_skills)}\n"
                f"Verified Repository Facts:\n" + "\n".join(f"- {b}" for b in bullets) + "\n\n"
                "Rewrite each repository fact into a concise, truthful resume bullet. "
                "STRICT RULE: Do NOT invent any numbers, percentages, QPS, latency, user counts, or unverified tools."
            )
            res = await router.generate_text(prompt=prompt, temperature=0.1)
            llm_lines = [l.lstrip("-•* ").strip() for l in res.text.splitlines() if l.strip()]
            if llm_lines:
                bullets = llm_lines[:len(repos[:4]) + 2]
                generation_mode = f"llm:{res.provider}/{res.model}"
                tokens_used += res.prompt_tokens + res.completion_tokens
        except (LLMNotConfiguredError, LLMProviderError):
            pass

    skills_line = ", ".join(verified_skills or alignment.get("partial_skills") or [])
    md_sections = [
        f"# {profile.get('name') or state.get('github_username')}",
        f"GitHub: https://github.com/{profile.get('username', state.get('github_username'))}",
        "",
        f"## Target Role: {state.get('job_role', 'Software Engineer')}",
        "",
        "## Verified Technical Skills",
        skills_line if skills_line else "No verified skills matched against job requirements yet.",
        "",
        "## Engineering Projects (Repository-Verified)",
        *[f"- {b}" for b in bullets],
    ]
    if alignment.get("self_reported_skills"):
        md_sections.extend(["", "## Additional Self-Reported Skills", ", ".join(alignment["self_reported_skills"])])

    stages = emit_stage({**state, "stages": stages}, "resume_generation", "completed", f"Generated {len(bullets)} resume bullets ({generation_mode}).")
    return {
        "stages": stages,
        "tokens_used": tokens_used,
        "resume_draft": {
            "bullets": bullets,
            "markdown": "\n".join(md_sections),
            "generation_mode": generation_mode,
        },
    }
