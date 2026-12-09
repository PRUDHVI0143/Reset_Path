"""Agent 10: Evidence Checker Agent — independently validates citations and resume claims."""
from typing import Any, Dict
from backend.agents.supervisor import emit_stage
from backend.services.verification import EvidenceChecker
from backend.workflows.state import CareerWorkflowState


async def evidence_checker_node(state: CareerWorkflowState) -> Dict[str, Any]:
    stages = emit_stage(state, "evidence_verification", "running", "Verifying source citations and resume claims.")
    checker = EvidenceChecker()

    ev_check = checker.verify_evidences(
        evidences=state.get("evidences") or [],
        parsed_files_by_repo=state.get("parsed_files_by_repo") or {},
    )
    resume_draft = state.get("resume_draft") or {}
    alignment = state.get("alignment") or {}
    repo_names = [r.get("name", "") for r in (state.get("github_profile") or {}).get("repos", [])]

    bullet_check = checker.verify_resume_bullets(
        bullets=resume_draft.get("bullets") or [],
        verified_skills=alignment.get("verified_skills") or [],
        repo_names=repo_names,
        student_confirmed_metrics=state.get("student_confirmed_metrics"),
    )

    retry_count = int(state.get("retry_count") or 0)
    max_retries = int(state.get("max_retries") or 2)
    needs_revision = bool(bullet_check["flagged_bullets"]) and retry_count < max_retries

    # Always strip flagged bullets from final verified draft
    clean_bullets = bullet_check["verified_bullets"]
    updated_draft = {
        **resume_draft,
        "bullets": clean_bullets,
    }

    status_msg = (
        f"Verified {len(ev_check['verified_evidences'])} citations ({ev_check['citation_validity_pct']}% valid); "
        f"flagged {len(bullet_check['flagged_bullets'])} unsupported claims."
    )
    stages = emit_stage({**state, "stages": stages}, "evidence_verification", "completed", status_msg)

    return {
        "stages": stages,
        "evidences": ev_check["verified_evidences"],
        "resume_draft": updated_draft,
        "retry_count": retry_count + (1 if needs_revision else 0),
        "verification_report": {
            "citation_validity_pct": ev_check["citation_validity_pct"],
            "rejected_citations_count": len(ev_check["rejected_evidences"]),
            "flagged_bullets": bullet_check["flagged_bullets"],
            "unsupported_claim_rate_pct": bullet_check["unsupported_claim_rate_pct"],
            "needs_revision": needs_revision,
        },
    }
