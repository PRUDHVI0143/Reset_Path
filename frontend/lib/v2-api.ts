// Reset Path 2.0 — FastAPI /api/v2 Client & SSE Streamer

import { createClient } from "@/utils/supabase/client";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");

export async function authHeaders(extra?: Record<string, string>): Promise<Record<string, string>> {
  const headers: Record<string, string> = { ...(extra || {}) };
  if (typeof window !== "undefined") {
    try {
      const supabase = createClient();
      const { data } = await supabase.auth.getSession();
      const token = data.session?.access_token;
      if (token) {
        headers.Authorization = `Bearer ${token}`;
      }
    } catch {
      // Fall back to unauthenticated headers if Supabase session is unavailable
    }
  }
  return headers;
}

export interface AgentStageEvent {
  stage: string;
  status: "pending" | "running" | "completed" | "failed";
  detail: string;
  timestamp: string;
}

export interface AgentRunState {
  id: string;
  status: "pending" | "running" | "completed" | "failed";
  current_stage?: string;
  stages: AgentStageEvent[];
  report_id?: string;
  error_message?: string;
}

export async function fetchV2Health() {
  const res = await fetch(`${API_BASE}/api/v2/health`);
  if (!res.ok) throw new Error(`Backend health check failed (${res.status})`);
  return res.json();
}

export async function startCareerAnalysisV2(payload: {
  github_username: string;
  company_name: string;
  job_role: string;
  job_description?: string;
  weekly_study_hours?: number;
}) {
  const res = await fetch(`${API_BASE}/api/v2/career/analyze`, {
    method: "POST",
    headers: await authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => null);
    throw new Error(err?.detail || `Failed to start analysis (${res.status})`);
  }
  return res.json() as Promise<{ run_id: string; status: string; stream_url: string }>;
}

export function subscribeToRunStream(
  runId: string,
  onUpdate: (run: AgentRunState) => void,
  onError?: (err: unknown) => void
): () => void {
  const controller = new AbortController();

  (async () => {
    try {
      const headers = await authHeaders({ Accept: "text/event-stream" });
      const res = await fetch(`${API_BASE}/api/v2/runs/${runId}/stream`, {
        headers,
        signal: controller.signal,
      });
      if (!res.ok || !res.body) {
        throw new Error(`Run stream failed (${res.status})`);
      }
      const reader = res.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const events = buffer.split("\n\n");
        buffer = events.pop() || "";
        for (const evt of events) {
          for (const line of evt.split("\n")) {
            if (!line.startsWith("data:")) continue;
            const raw = line.slice(5).trim();
            if (!raw) continue;
            try {
              const parsed: AgentRunState = JSON.parse(raw);
              onUpdate(parsed);
              if (parsed.status === "completed" || parsed.status === "failed") {
                controller.abort();
                return;
              }
            } catch (err) {
              onError?.(err);
            }
          }
        }
      }
    } catch (err: any) {
      if (err?.name !== "AbortError") {
        onError?.(err);
      }
    }
  })();

  return () => controller.abort();
}

export async function fetchV2Report(reportId: string) {
  const res = await fetch(`${API_BASE}/api/v2/reports/${reportId}`, {
    headers: await authHeaders(),
  });
  if (!res.ok) throw new Error(`Failed to fetch report (${res.status})`);
  return res.json();
}

export function mapV2ReportToCareerView(v2: any) {
  const profile = v2.github_profile || {};
  const alignment = v2.alignment || {};
  const verified = alignment.verified_skills || [];
  const partial = alignment.partial_skills || [];
  const missing = alignment.missing_skills || [];
  const repos = profile.repos || [];
  const evidences = v2.evidences || [];
  const score = Math.round(alignment.estimated_skill_alignment || 0);

  const primaryLangs = Array.from(
    new Set(repos.map((r: any) => r.language).filter(Boolean))
  ) as string[];

  const real_github_projects = repos.map((r: any) => {
    const repoEvs = evidences.filter((e: any) => e.repo_name === r.name);
    return {
      repo_name: r.name,
      repo_url: r.url,
      language: r.language || "Software Development",
      stars: r.stars || 0,
      description: r.description || `Repository by @${profile.username || ""}`,
      relevance_to_company: `Verified ${repoEvs.length} source-code evidence citations in ${r.name}.`,
      cv_star_bullets: repoEvs.length
        ? repoEvs.slice(0, 3).map((e: any) => `${e.explanation} (${e.file_path}#L${e.start_line}-L${e.end_line})`)
        : [`Implemented ${r.name} using ${r.language || "software engineering"} (${r.url}).`],
      interview_defense_script: {
        elevator_pitch: `${r.name}: ${r.description || "Public GitHub project"}`,
        key_technical_tradeoff: "Modular architecture verified via static source-code analysis.",
      },
    };
  });

  const project_recommendations = (v2.project_recommendations || []).map((p: any) => ({
    project_title: p.project_title,
    domain_tag: p.target_skill || "Architecture",
    difficulty: p.difficulty || "Intermediate",
    tech_stack: [p.target_skill, ...verified.slice(0, 2)].filter(Boolean),
    architecture_overview: p.architecture,
    cv_star_bullets: p.learning_objectives || [],
    interview_explanation_script: {
      elevator_pitch: p.architecture,
      key_technical_tradeoff: (p.testing_requirements || [])[0] || "Automated verification and modular boundaries.",
      quantified_result: "Target: verifiable implementation & test coverage.",
    },
  }));

  const skill_matrix = [
    ...verified.map((s: string) => ({
      skill_name: s,
      category: "Candidate Verified Skill",
      mastery_level: "Verified in Source Code",
      status: "Mastered",
      company_relevance: "High",
      action: "Highlight with repository citation.",
    })),
    ...partial.map((s: string) => ({
      skill_name: s,
      category: "Dependency Declared",
      mastery_level: "Partially Supported",
      status: "Intermediate",
      company_relevance: "Medium",
      action: "Add direct implementation usage and tests.",
    })),
    ...missing.map((s: string) => ({
      skill_name: s,
      category: "Job Requirement Gap",
      mastery_level: "Skill Gap to Fill",
      status: "Skill Gap to Fill",
      company_relevance: "Critical",
      action: `Build a documented project demonstrating ${s}.`,
    })),
  ];

  const allRequired = Array.from(new Set([...verified, ...missing]));
  const atsScore = allRequired.length > 0 ? Math.round((verified.length / allRequired.length) * 100) : score;
  const ats_keywords = {
    matched: verified,
    missing: missing,
    all: allRequired,
  };
  const ats_scanner = {
    ats_score: atsScore,
    matched_keywords: verified,
    missing_keywords: missing,
    critical_gap_keywords: missing.slice(0, 3),
    action_recommendation: missing.length
      ? `Add verified evidence or projects covering ${missing.slice(0, 3).join(", ")} to raise keyword alignment.`
      : "All required keywords are backed by repository evidence.",
  };

  const comp = alignment.components || {};
  const radar_data = [
    { dimension: "Language Mastery", candidateScore: Math.round(comp.required_skills_score ?? score), companyBar: 85 },
    { dimension: "System Design", candidateScore: Math.round(comp.project_coverage_score ?? score), companyBar: 85 },
    { dimension: "Domain Mastery", candidateScore: Math.round(comp.preferred_skills_score ?? score), companyBar: 80 },
    { dimension: "Testing & CI/CD", candidateScore: Math.round(comp.engineering_practices_score ?? 0), companyBar: 80 },
    { dimension: "Architecture Defense", candidateScore: Math.round(comp.evidence_quality_score ?? score), companyBar: 85 },
  ];

  const companyLabel = v2.company_name || "Target Company";
  const roleLabel = v2.job_role || "Software Engineer";
  const topRepoName = repos[0]?.name || "your GitHub repositories";
  const interview_rounds = [
    {
      round_number: 1,
      title: "Round 1: Online Assessment / DSA Screening",
      focus: "Data Structures, Algorithms, and Problem Solving",
      duration: "60 - 90 Mins",
      key_topics: ["Arrays & Hashing", "Trees & Graphs", "Dynamic Programming", "Complexity Analysis"],
      preparation_tips: [
        `Focus on clean time/space complexity explanations for ${roleLabel} screening.`,
        ...(missing.length ? [`Review core concepts in ${missing.slice(0, 2).join(" & ")}.`] : []),
      ],
    },
    {
      round_number: 2,
      title: "Round 2: Low-Level Design (LLD) & Coding",
      focus: "Modular Code, API Contracts, Testing, and Error Handling",
      duration: "60 Mins",
      key_topics: ["Clean Architecture", "Schema Validation", "Unit & Integration Testing", "Concurrency"],
      preparation_tips: [
        "Walk through edge cases and input validation before coding.",
        "Explain modular boundaries and testability trade-offs.",
      ],
    },
    {
      round_number: 3,
      title: "Round 3: High-Level System Design (HLD)",
      focus: "Scalability, Caching, Databases, and Reliability",
      duration: "60 Mins",
      key_topics: ["API Gateway", "Database Indexing", "Caching Strategies", "Fault Tolerance"],
      preparation_tips: [
        "Quantify read/write ratios and identify single points of failure.",
        "Justify SQL vs NoSQL and async queue choices.",
      ],
    },
    {
      round_number: 4,
      title: "Round 4: GitHub Projects Deep-Dive & Defense",
      focus: `Technical walkthrough of ${topRepoName} and verified repositories`,
      duration: "45 - 60 Mins",
      key_topics: ["Verified Architecture Decisions", "Dependency Trade-offs", "Debugging & Bottlenecks"],
      preparation_tips: [
        `Be ready to defend implementation choices in ${topRepoName} using exact file references.`,
        "Use the Project Chat and AI Mock Interview tools to practice live defense.",
      ],
    },
    {
      round_number: 5,
      title: "Round 5: Engineering Leadership & Behavioral",
      focus: `STAR behavioral scenarios and ${companyLabel} engineering collaboration`,
      duration: "45 Mins",
      key_topics: ["Ownership", "Conflict Resolution", "Code Review Culture", "Incident Postmortems"],
      preparation_tips: [
        "Structure answers with Situation, Task, Action, and measurable Result.",
      ],
    },
  ];

  return {
    id: v2.id,
    github_username: profile.username || "",
    company_name: companyLabel,
    job_role: roleLabel,
    match_score: score,
    result: {
      match_score: score,
      verdict_badge: score >= 75 ? "Strong Alignment" : "Skill Gaps Identified",
      fit_verdict: alignment.disclaimer || "Estimated skill-alignment based on verified repository evidence.",
      score_explanation: `Estimated alignment of ${score}% (${alignment.formula || "Weighted Hybrid"}). Verified: ${verified.length}, Missing: ${missing.length}.`,
      radar_data,
      score_breakdown: [
        {
          category: "Required Skills Coverage",
          score_impact: `${alignment.components?.required_skills_score ?? 0}/100`,
          status: verified.length ? "Matched" : "Gap",
          reason: `Verified: ${verified.join(", ") || "None"}`,
        },
        {
          category: "Evidence Quality",
          score_impact: `${alignment.components?.evidence_quality_score ?? 0}/100`,
          status: "Verified",
          reason: `${evidences.length} source-code citations checked.`,
        },
        {
          category: "Missing Skills",
          score_impact: `${missing.length} Gaps`,
          status: missing.length ? "Skill Gap" : "Matched",
          reason: missing.join(", ") || "No missing required skills.",
        },
      ],
      github_profile: {
        username: profile.username || "",
        name: profile.name || profile.username || "",
        avatar_url: profile.avatar_url || "",
        public_repos: profile.public_repos || repos.length,
        followers: profile.followers || 0,
        primary_languages: primaryLangs,
      },
      ats_keywords,
      ats_scanner,
      tech_overlap_summary: {
        company_type: v2.company_name || "Target Company",
        display_required_tech: allRequired,
        matched_tech: verified,
        missing_tech: missing,
        must_have_tech: allRequired,
        nice_to_have_tech: partial,
      },
      real_github_projects,
      project_recommendations,
      skill_matrix,
      rebuilt_resume_markdown: v2.resume?.markdown || "",
      interview_rounds,
    },
  };
}

export async function fetchV2History() {
  const res = await fetch(`${API_BASE}/api/v2/history`, {
    headers: await authHeaders(),
  });
  if (!res.ok) return [];
  return res.json();
}

export async function chatWithProjectV2(payload: {
  question: string;
  repo_name?: string;
  user_id?: string;
}) {
  const res = await fetch(`${API_BASE}/api/v2/chat/project`, {
    method: "POST",
    headers: await authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Project chat failed (${res.status})`);
  return res.json();
}

export async function shareV2Report(reportId: string) {
  const res = await fetch(`${API_BASE}/api/v2/reports/${reportId}/share`, {
    method: "POST",
    headers: await authHeaders(),
  });
  if (!res.ok) throw new Error(`Share failed (${res.status})`);
  return res.json() as Promise<{ report_id: string; share_token: string; share_path: string }>;
}

export async function exportV2Report(reportId: string, format: "pdf" | "docx" | "markdown") {
  const res = await fetch(`${API_BASE}/api/v2/reports/${reportId}/export?format=${format}`, {
    headers: await authHeaders(),
  });
  if (!res.ok) throw new Error(`Export failed (${res.status})`);
  return res.blob();
}

export async function chatWithCoachV2(payload: {
  message: string;
  report_id?: string;
  user_id?: string;
}) {
  const res = await fetch(`${API_BASE}/api/v2/chat/coach`, {
    method: "POST",
    headers: await authHeaders({ "Content-Type": "application/json" }),
    body: JSON.stringify(payload),
  });
  if (!res.ok) throw new Error(`Coach chat failed (${res.status})`);
  return res.json();
}
