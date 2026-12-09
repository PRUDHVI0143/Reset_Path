"""
LangGraph Career Intelligence Workflow (Plan -> Act -> Observe -> Check -> Adapt).
"""
from typing import Any, Dict
from langgraph.graph import StateGraph, END

from backend.agents.supervisor import supervisor_plan_node, emit_stage
from backend.agents.code_analyst import code_analyst_node
from backend.agents.job_analyst import job_analyst_node
from backend.agents.skill_matcher import skill_matcher_node
from backend.agents.resume_agent import resume_agent_node
from backend.agents.career_coach import project_and_roadmap_node
from backend.agents.evidence_checker import evidence_checker_node
from backend.workflows.state import CareerWorkflowState


def _route_after_verification(state: CareerWorkflowState) -> str:
    verification = state.get("verification_report") or {}
    if verification.get("needs_revision"):
        return "revise_resume"
    return "finalize"


async def finalize_report_node(state: CareerWorkflowState) -> Dict[str, Any]:
    stages = emit_stage(state, "report_generation", "running", "Assembling verified career intelligence report.")
    profile = state.get("github_profile") or {}
    alignment = state.get("alignment") or {}
    verification = state.get("verification_report") or {}
    resume_draft = state.get("resume_draft") or {}

    report = {
        "run_id": state.get("run_id"),
        "github_profile": profile,
        "job_intelligence": state.get("job_intel") or {},
        "alignment": alignment,
        "evidences": state.get("evidences") or [],
        "resume": resume_draft,
        "project_recommendations": state.get("project_recommendations") or [],
        "learning_roadmap": state.get("learning_roadmap") or {},
        "verification": verification,
        "errors": state.get("errors") or [],
        "tokens_used": int(state.get("tokens_used") or 0),
    }

    stages = emit_stage({**state, "stages": stages}, "report_generation", "completed", "Verified report ready.")
    return {"stages": stages, "final_report": report}


def build_career_graph():
    graph = StateGraph(CareerWorkflowState)

    graph.add_node("supervisor_plan", supervisor_plan_node)
    graph.add_node("code_analyst", code_analyst_node)
    graph.add_node("job_analyst", job_analyst_node)
    graph.add_node("skill_matcher", skill_matcher_node)
    graph.add_node("resume_agent", resume_agent_node)
    graph.add_node("project_and_roadmap", project_and_roadmap_node)
    graph.add_node("evidence_checker", evidence_checker_node)
    graph.add_node("finalize_report", finalize_report_node)

    graph.set_entry_point("supervisor_plan")
    graph.add_edge("supervisor_plan", "code_analyst")
    graph.add_edge("code_analyst", "job_analyst")
    graph.add_edge("job_analyst", "skill_matcher")
    graph.add_edge("skill_matcher", "resume_agent")
    graph.add_edge("resume_agent", "project_and_roadmap")
    graph.add_edge("project_and_roadmap", "evidence_checker")

    graph.add_conditional_edges(
        "evidence_checker",
        _route_after_verification,
        {
            "revise_resume": "resume_agent",
            "finalize": "finalize_report",
        },
    )
    graph.add_edge("finalize_report", END)

    return graph.compile()
