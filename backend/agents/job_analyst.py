"""Agent 3: Job Intelligence Agent — parses actual job descriptions without fabricating requirements."""
from typing import Any, Dict
from backend.agents.supervisor import emit_stage
from backend.tools.job_parser import parse_job_description
from backend.workflows.state import CareerWorkflowState


async def job_analyst_node(state: CareerWorkflowState) -> Dict[str, Any]:
    stages = emit_stage(state, "job_description_analysis", "running", "Extracting required and preferred skills from job description.")
    job_intel = parse_job_description(
        raw_text=state.get("job_description", ""),
        company_name=state.get("company_name", ""),
        job_role=state.get("job_role", ""),
    )
    detail = (
        f"Extracted {len(job_intel['required_skills'])} required and {len(job_intel['preferred_skills'])} preferred skills."
        if job_intel["has_job_description"]
        else "No job description provided; analysis limitations recorded."
    )
    stages = emit_stage({**state, "stages": stages}, "job_description_analysis", "completed", detail)
    return {"stages": stages, "job_intel": job_intel}
