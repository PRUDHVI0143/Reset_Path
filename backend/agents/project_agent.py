"""Agent 8: AI Project Recommendation Agent — proposes non-duplicate projects for missing skills."""
from typing import Any, Dict, List
from backend.workflows.state import CareerWorkflowState


async def project_agent_node(state: CareerWorkflowState) -> Dict[str, Any]:
    alignment = state.get("alignment") or {}
    missing = alignment.get("missing_skills") or []
    existing_names = {r.get("name", "").lower() for r in (state.get("github_profile") or {}).get("repos", [])}

    recommendations: List[Dict[str, Any]] = []
    for idx, skill in enumerate(missing[:3], start=1):
        title = f"{skill} Production Service"
        if title.lower() in existing_names:
            title = f"{skill} Distributed Extension"
        recommendations.append(
            {
                "project_title": title,
                "target_skill": skill,
                "difficulty": "Intermediate" if idx <= 2 else "Advanced",
                "architecture": f"Modular service demonstrating {skill} with automated tests, containerization, and clear API boundaries.",
                "testing_requirements": [
                    f"Unit tests covering core {skill} logic",
                    "Integration tests verifying API contracts and error handling",
                ],
                "learning_objectives": [
                    f"Demonstrate verifiable implementation of {skill} in source code",
                    "Document architectural trade-offs in README.md",
                ],
            }
        )
    return {"project_recommendations": recommendations}
