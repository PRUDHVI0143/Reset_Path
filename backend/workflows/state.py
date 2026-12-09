"""Shared LangGraph workflow states for Reset Path 2.0."""
from typing import Any, Callable, Dict, List, Optional, TypedDict


class CareerWorkflowState(TypedDict, total=False):
    run_id: str
    user_id: str
    github_username: str
    company_name: str
    job_role: str
    job_description: str
    weekly_study_hours: int
    self_reported_skills: List[str]
    student_confirmed_metrics: List[str]

    # Plan & orchestration
    plan: List[str]
    retry_count: int
    max_retries: int
    token_budget: int
    tokens_used: int
    stages: List[Dict[str, Any]]
    errors: List[str]

    # Agent outputs
    github_profile: Dict[str, Any]
    repo_inspections: List[Dict[str, Any]]
    parsed_files_by_repo: Dict[str, Dict[str, int]]
    evidences: List[Dict[str, Any]]
    practices: List[str]
    job_intel: Dict[str, Any]
    alignment: Dict[str, Any]
    resume_draft: Dict[str, Any]
    project_recommendations: List[Dict[str, Any]]
    learning_roadmap: Dict[str, Any]
    verification_report: Dict[str, Any]
    final_report: Dict[str, Any]

    # Optional event callback for SSE streaming
    on_stage_event: Optional[Callable[[Dict[str, Any]], None]]
