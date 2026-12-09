"""Progress Monitoring Service for Reset Path 2.0."""
from typing import Any, Dict, List


def compare_snapshots(previous: Dict[str, Any] | None, current: Dict[str, Any]) -> Dict[str, Any]:
    if not previous:
        return {
            "is_baseline": True,
            "score_delta": 0.0,
            "newly_verified_skills": current.get("verified_skills", []),
            "resolved_gaps": [],
            "commit_changes_detected": True,
        }

    prev_score = float(previous.get("estimated_skill_alignment", 0.0))
    curr_score = float(current.get("estimated_skill_alignment", 0.0))
    prev_skills = set(previous.get("verified_skills", []))
    curr_skills = set(current.get("verified_skills", []))
    prev_missing = set(previous.get("missing_skills", []))
    curr_missing = set(current.get("missing_skills", []))

    prev_shas = previous.get("commit_shas", {})
    curr_shas = current.get("commit_shas", {})

    return {
        "is_baseline": False,
        "score_delta": round(curr_score - prev_score, 2),
        "newly_verified_skills": sorted(curr_skills - prev_skills),
        "resolved_gaps": sorted(prev_missing - curr_missing),
        "commit_changes_detected": prev_shas != curr_shas,
    }
