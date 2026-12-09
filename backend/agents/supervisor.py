"""Agent 1: Supervisor Agent — plans, coordinates, monitors, and enforces budgets."""
from datetime import datetime, timezone
from typing import Any, Dict, List
from backend.workflows.state import CareerWorkflowState


def emit_stage(state: CareerWorkflowState, stage: str, status: str, detail: str = "") -> List[Dict[str, Any]]:
    stages = list(state.get("stages") or [])
    event = {
        "stage": stage,
        "status": status,  # pending, running, completed, failed
        "detail": detail,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
    # Update existing stage entry or append
    updated = False
    for idx, s in enumerate(stages):
        if s["stage"] == stage:
            stages[idx] = event
            updated = True
            break
    if not updated:
        stages.append(event)

    cb = state.get("on_stage_event")
    if cb:
        try:
            cb(event)
        except Exception:
            pass
    return stages


async def supervisor_plan_node(state: CareerWorkflowState) -> Dict[str, Any]:
    plan = [
        "github_extraction",
        "code_analysis",
        "job_description_analysis",
        "skill_matching",
        "resume_generation",
        "project_and_roadmap",
        "evidence_verification",
        "report_generation",
    ]
    initial_stages = [
        {"stage": s, "status": "pending", "detail": "", "timestamp": datetime.now(timezone.utc).isoformat()}
        for s in plan
    ]
    state_copy = dict(state)
    state_copy["stages"] = initial_stages
    stages = emit_stage(state_copy, "supervisor_planning", "completed", "Created 8-stage execution plan.")
    return {
        "plan": plan,
        "retry_count": 0,
        "stages": stages,
        "errors": list(state.get("errors") or []),
        "tokens_used": int(state.get("tokens_used") or 0),
    }
