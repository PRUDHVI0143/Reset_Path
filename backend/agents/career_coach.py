"""Agent 7: Career Coach Agent — builds weekly learning plans tailored to gaps and study hours."""
from typing import Any, Dict, List
from backend.agents.supervisor import emit_stage
from backend.agents.project_agent import project_agent_node
from backend.workflows.state import CareerWorkflowState


async def project_and_roadmap_node(state: CareerWorkflowState) -> Dict[str, Any]:
    stages = emit_stage(state, "project_and_roadmap", "running", "Generating project recommendations and learning roadmap.")
    proj_out = await project_agent_node(state)
    alignment = state.get("alignment") or {}
    missing = alignment.get("missing_skills") or []
    weekly_hours = max(2, int(state.get("weekly_study_hours") or 10))

    weeks: List[Dict[str, Any]] = []
    for week_idx, skill in enumerate(missing[:4], start=1):
        weeks.append(
            {
                "week": week_idx,
                "focus_skill": skill,
                "allocated_hours": weekly_hours,
                "tasks": [
                    f"Review official {skill} documentation and core patterns ({max(1, weekly_hours // 3)}h)",
                    f"Implement a small working module using {skill} with tests ({max(1, weekly_hours // 2)}h)",
                    f"Push documented commits to GitHub and practice explaining trade-offs ({max(1, weekly_hours - (weekly_hours // 3) - (weekly_hours // 2))}h)",
                ],
            }
        )

    roadmap = {
        "weekly_study_hours": weekly_hours,
        "total_weeks": len(weeks),
        "weeks": weeks,
        "note": "Roadmap adapts as new commits and skills are verified." if weeks else "No missing required skills detected from the provided job description.",
    }

    stages = emit_stage(
        {**state, "stages": stages},
        "project_and_roadmap",
        "completed",
        f"Prepared {len(proj_out['project_recommendations'])} project specs and {len(weeks)}-week plan.",
    )
    return {
        "stages": stages,
        "project_recommendations": proj_out["project_recommendations"],
        "learning_roadmap": roadmap,
    }
