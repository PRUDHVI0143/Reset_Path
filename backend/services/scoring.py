"""
Deterministic Hybrid Skill Matching & Scoring Engine for Reset Path 2.0.
Implements the documented 0-100 weighted alignment formula:
  Final Score = Required Skills * 0.40 + Preferred Skills * 0.15
              + Evidence Quality * 0.25 + Project Coverage * 0.10
              + Engineering Practices * 0.10
Never describes the score as a hiring probability or invents scores when evidence is empty.
"""
from typing import Any, Dict, List
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.tools.code_parser import has_whole_token

WEIGHTS = {
    "required_skills": 0.40,
    "preferred_skills": 0.15,
    "evidence_quality": 0.25,
    "project_coverage": 0.10,
    "engineering_practices": 0.10,
}


def compute_tfidf_similarity(corpus_a: str, corpus_b: str) -> float:
    if not corpus_a.strip() or not corpus_b.strip():
        return 0.0
    try:
        vec = TfidfVectorizer(stop_words="english")
        mat = vec.fit_transform([corpus_a, corpus_b])
        sim = float(cosine_similarity(mat[0:1], mat[1:2])[0][0])
        return round(max(0.0, min(1.0, sim)), 4)
    except Exception:
        return 0.0


def _skill_matches_evidence(req_skill: str, evidences: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    req_norm = req_skill.strip().lower()
    matched = []
    for ev in evidences:
        ev_skill = (ev.get("skill_name") or "").strip().lower()
        excerpt = (ev.get("excerpt") or "").lower()
        if ev_skill == req_norm or has_whole_token(ev_skill, req_norm) or has_whole_token(excerpt, req_norm):
            matched.append(ev)
    return matched


def calculate_hybrid_alignment(
    required_skills: List[str],
    preferred_skills: List[str],
    evidences: List[Dict[str, Any]],
    repos: List[Dict[str, Any]],
    practices: List[str],
    self_reported_skills: List[str] | None = None,
    job_description_text: str = "",
) -> Dict[str, Any]:
    self_reported = [s.strip() for s in (self_reported_skills or []) if s.strip()]
    limitations: List[str] = []

    if not repos:
        limitations.append("No public repositories were available for source-code inspection.")
    if not required_skills and not preferred_skills:
        limitations.append("No job-description requirements were provided; skill coverage cannot be benchmarked.")

    verified_skills: List[str] = []
    partial_skills: List[str] = []
    missing_skills: List[str] = []
    unknown_skills: List[str] = []

    req_points = 0.0
    for skill in required_skills:
        matches = _skill_matches_evidence(skill, evidences)
        if any(m.get("evidence_category") in {"implemented", "test", "config"} for m in matches):
            verified_skills.append(skill)
            req_points += 1.0
        elif matches:
            partial_skills.append(skill)
            req_points += 0.5
        else:
            missing_skills.append(skill)

    pref_points = 0.0
    for skill in preferred_skills:
        matches = _skill_matches_evidence(skill, evidences)
        if any(m.get("evidence_category") in {"implemented", "test", "config"} for m in matches):
            if skill not in verified_skills:
                verified_skills.append(skill)
            pref_points += 1.0
        elif matches:
            if skill not in partial_skills:
                partial_skills.append(skill)
            pref_points += 0.5

    # Component 1: Required skills (0-100)
    required_score = round((req_points / len(required_skills)) * 100.0, 2) if required_skills else 0.0

    # Component 2: Preferred skills (0-100)
    preferred_score = round((pref_points / len(preferred_skills)) * 100.0, 2) if preferred_skills else (100.0 if required_skills else 0.0)

    # Component 3: Evidence quality (0-100) based on implemented vs dependency_only ratio
    if evidences:
        impl_count = sum(1 for e in evidences if e.get("evidence_category") in {"implemented", "test", "config"})
        evidence_quality_score = round((impl_count / len(evidences)) * 100.0, 2)
    else:
        evidence_quality_score = 0.0

    # Component 4: Project coverage (0-100) combining repo count & TF-IDF similarity with JD
    repo_corpus = " ".join(f"{r.get('name', '')} {r.get('description', '')} {r.get('language', '')}" for r in repos)
    tfidf_sim = compute_tfidf_similarity(repo_corpus, job_description_text) if job_description_text else 0.0
    repo_depth = min(1.0, len(repos) / 5.0) if repos else 0.0
    project_coverage_score = round((repo_depth * 60.0 + tfidf_sim * 40.0), 2) if repos else 0.0

    # Component 5: Engineering practices (0-100) — tests, CI/CD, Docker
    unique_practices = sorted(set(practices))
    engineering_practices_score = round(min(100.0, len(unique_practices) * 33.34), 2)

    if not repos or (not required_skills and not preferred_skills):
        final_score = 0.0
    else:
        final_score = round(
            required_score * WEIGHTS["required_skills"]
            + preferred_score * WEIGHTS["preferred_skills"]
            + evidence_quality_score * WEIGHTS["evidence_quality"]
            + project_coverage_score * WEIGHTS["project_coverage"]
            + engineering_practices_score * WEIGHTS["engineering_practices"],
            2,
        )

    return {
        "estimated_skill_alignment": final_score,
        "formula": (
            "Required*0.40 + Preferred*0.15 + EvidenceQuality*0.25 "
            "+ ProjectCoverage*0.10 + EngineeringPractices*0.10"
        ),
        "components": {
            "required_skills_score": required_score,
            "preferred_skills_score": preferred_score,
            "evidence_quality_score": evidence_quality_score,
            "project_coverage_score": project_coverage_score,
            "engineering_practices_score": engineering_practices_score,
            "tfidf_jd_similarity": tfidf_sim,
        },
        "verified_skills": verified_skills,
        "partial_skills": partial_skills,
        "self_reported_skills": self_reported,
        "missing_skills": missing_skills,
        "unknown_skills": unknown_skills,
        "practices_detected": unique_practices,
        "limitations": limitations,
        "disclaimer": "Estimated skill-alignment score reflects code evidence vs. stated requirements and is not a hiring probability.",
    }
