"use client";

import React, { useEffect, useState } from "react";
import { CheckCircle2, Circle, Loader2, XCircle, Activity, Clock } from "lucide-react";
import { AgentStageEvent } from "@/lib/v2-api";
import { useTheme } from "./ThemeProvider";

const STAGE_ORDER = [
  "supervisor_planning",
  "github_extraction",
  "code_analysis",
  "job_description_analysis",
  "skill_matching",
  "resume_generation",
  "project_and_roadmap",
  "evidence_verification",
  "report_generation",
];

const STAGE_LABELS: Record<string, string> = {
  supervisor_planning: "Supervisor Planning",
  github_extraction: "GitHub Extraction",
  code_analysis: "Source Code Analysis (Parallel)",
  job_description_analysis: "Job Description Analysis",
  skill_matching: "Hybrid Skill Matching",
  resume_generation: "Truthful Resume Generation",
  project_and_roadmap: "Project & Roadmap Synthesis",
  evidence_verification: "Evidence Verification",
  report_generation: "Final Report Generation",
};

interface Props {
  stages: AgentStageEvent[];
  overallStatus: "pending" | "running" | "completed" | "failed";
}

export default function LiveAgentActivityPanel({ stages, overallStatus }: Props) {
  const { theme } = useTheme();
  const isLight = theme === "light";
  const [elapsedSec, setElapsedSec] = useState(0);

  useEffect(() => {
    if (overallStatus === "completed" || overallStatus === "failed") return;
    const t = setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => clearInterval(t);
  }, [overallStatus]);

  const stageMap = new Map(stages.map((s) => [s.stage, s]));
  const displayStages: AgentStageEvent[] = STAGE_ORDER.map(
    (key) =>
      stageMap.get(key) || {
        stage: key,
        status: "pending",
        detail: "",
        timestamp: "",
      }
  );

  const completedCount = displayStages.filter((s) => s.status === "completed").length;
  const pct = Math.max(8, Math.round((completedCount / displayStages.length) * 100));

  return (
    <div className="surface-card p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Activity className={`w-4 h-4 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
          <h3 className="text-sm font-semibold">Live Agent Activity</h3>
        </div>
        <div className="flex items-center gap-2.5 text-xs">
          <span className={`inline-flex items-center gap-1 font-mono ${isLight ? "text-[#607568]" : "text-[#94A3B8]"}`}>
            <Clock className="w-3.5 h-3.5" />
            <span>{elapsedSec}s</span>
          </span>
          <span className={`font-mono font-semibold ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`}>
            {completedCount}/{displayStages.length}
          </span>
          <span
            className={`font-medium px-2.5 py-0.5 rounded-md capitalize ${
              overallStatus === "completed"
                ? isLight
                  ? "bg-[#D1FAE5] text-[#183B2B]"
                  : "bg-[#6366F1]/20 text-[#A78BFA]"
                : overallStatus === "failed"
                ? "bg-rose-500/15 text-rose-500"
                : isLight
                ? "bg-[#F4FAF6] text-[#607568] border border-[#DDEBE1]"
                : "bg-[#0B1020] text-[#94A3B8] border border-[#29334D]"
            }`}
          >
            {overallStatus}
          </span>
        </div>
      </div>

      {/* Progress Bar */}
      <div className={`w-full h-1.5 rounded-full overflow-hidden ${isLight ? "bg-[#DDEBE1]" : "bg-[#29334D]"}`}>
        <div
          className={`h-full transition-all duration-300 ease-out ${isLight ? "bg-[#39865A]" : "bg-[#6366F1]"}`}
          style={{ width: `${pct}%` }}
        />
      </div>

      <div className="space-y-2">
        {displayStages.map((st) => (
          <div
            key={st.stage}
            className={`flex items-start justify-between gap-3 p-2.5 rounded-lg border text-xs transition-colors ${
              st.status === "running"
                ? isLight
                  ? "bg-[#D1FAE5]/45 border-[#39865A]"
                  : "bg-[#6366F1]/15 border-[#6366F1]"
                : isLight
                ? "bg-[#F4FAF6]/70 border-[#DDEBE1]"
                : "bg-[#0B1020]/70 border-[#29334D]"
            }`}
          >
            <div className="flex items-start gap-2.5">
              {st.status === "completed" ? (
                <CheckCircle2
                  className={`w-4 h-4 shrink-0 mt-0.5 ${
                    isLight ? "text-[#39865A]" : "text-[#60A5FA]"
                  }`}
                />
              ) : st.status === "running" ? (
                <Loader2
                  className={`w-4 h-4 shrink-0 mt-0.5 animate-spin ${
                    isLight ? "text-[#39865A]" : "text-[#A78BFA]"
                  }`}
                />
              ) : st.status === "failed" ? (
                <XCircle className="w-4 h-4 shrink-0 mt-0.5 text-rose-500" />
              ) : (
                <Circle
                  className={`w-4 h-4 shrink-0 mt-0.5 ${
                    isLight ? "text-[#607568]/50" : "text-[#94A3B8]/50"
                  }`}
                />
              )}
              <div>
                <div className="font-semibold">{STAGE_LABELS[st.stage] || st.stage}</div>
                {st.detail && (
                  <p className={`mt-0.5 ${isLight ? "text-[#607568]" : "text-[#94A3B8]"}`}>
                    {st.detail}
                  </p>
                )}
              </div>
            </div>
            <span
              className={`text-[11px] font-medium capitalize shrink-0 ${
                isLight ? "text-[#607568]" : "text-[#94A3B8]"
              }`}
            >
              {st.status}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
