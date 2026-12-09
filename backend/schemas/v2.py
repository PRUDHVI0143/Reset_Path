"""Pydantic request and response schemas for /api/v2 endpoints."""
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class GitHubAnalyzeRequest(BaseModel):
    github_username: str = Field(..., min_length=1, max_length=200)
    max_repos: int = Field(default=5, ge=1, le=12)


class JobAnalyzeRequest(BaseModel):
    company_name: str = Field(default="", max_length=200)
    job_role: str = Field(default="", max_length=200)
    job_description: str = Field(..., min_length=10, max_length=20000)


class CareerAnalyzeV2Request(BaseModel):
    github_username: str = Field(..., min_length=1, max_length=200)
    company_name: str = Field(..., min_length=1, max_length=200)
    job_role: str = Field(..., min_length=1, max_length=200)
    job_description: str = Field(default="", max_length=20000)
    weekly_study_hours: int = Field(default=10, ge=1, le=80)
    self_reported_skills: List[str] = Field(default_factory=list)
    student_confirmed_metrics: List[str] = Field(default_factory=list)


class ResumeGenerateRequest(BaseModel):
    report_id: str
    student_confirmed_metrics: List[str] = Field(default_factory=list)


class InterviewStartRequest(BaseModel):
    report_id: Optional[str] = None
    github_username: Optional[str] = None
    job_role: str = Field(default="Software Engineer")
    mode: str = Field(default="technical", pattern="^(technical|behavioral|project_defense)$")


class InterviewAnswerRequest(BaseModel):
    session_id: str
    answer_text: str = Field(..., min_length=1, max_length=8000)


class ProjectChatRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    repo_name: Optional[str] = None
    user_id: str = Field(default="anonymous")


class CoachChatRequest(BaseModel):
    message: str = Field(..., min_length=2, max_length=2000)
    report_id: Optional[str] = None
    user_id: str = Field(default="anonymous")


class RoadmapGenerateRequest(BaseModel):
    missing_skills: List[str] = Field(default_factory=list)
    weekly_study_hours: int = Field(default=10, ge=1, le=80)
    career_goal: str = Field(default="Software Engineer")


class ProgressRecheckRequest(BaseModel):
    previous_report_id: str
    new_report_id: str
