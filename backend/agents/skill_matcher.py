"""Agent 4: Skill Matching Agent — deterministic hybrid scoring & gap prioritization."""
from typing import Any, Dict
from backend.agents.supervisor import emit_stage
from backend.services.scoring import calculate_hybrid_alignment
from backend.workflows.state import CareerWorkflowState


async def skill_matcher_node(state: CareerWorkflowState) -> Dict[str, Any]:
    stages = emit_stage(state, "skill_matching", "running", "Computing deterministic skill alignment and gaps.")
    job_intel = state.get("job_intel") or {}
    profile = state.get("github_profile") or {}

    alignment = calculate_hybrid_alignment(
        required_skills=job_intel.get("required_skills", []),
        preferred_skills=job_intel.get("preferred_skills", []),
        evidences=state.get("evidences", []),
        repos=profile.get("repos", []),
        practices=state.get("practices", []),
        self_reported_skills=state.get("self_reported_skills", []),
        job_description_text=state.get("job_description", ""),
    )

    stages = emit_stage(
        {**state, "stages": stages},
        "skill_matching",
        "completed",
        f"Alignment score: {alignment['estimated_skill_alignment']}% ({len(alignment['verified_skills'])} verified skills).",
    )
    return {"stages": stages, "alignment": alignment}
