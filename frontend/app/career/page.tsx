"use client";

import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import {
  Github,
  Building2,
  Briefcase,
  ArrowRight,
  ShieldCheck,
  CheckCircle2,
  Layers,
  Code2,
  TrendingUp,
  Zap,
  Check,
  FileText,
  Clock,
  ChevronRight,
  ChevronDown,
  ChevronUp,
  Target,
  X,
  AlertCircle,
  Loader2
} from "lucide-react";
import { analyzeCareerProfile, fetchCareerHistory } from "@/lib/api";
import { startCareerAnalysisV2, subscribeToRunStream, fetchV2Report, mapV2ReportToCareerView, AgentRunState } from "@/lib/v2-api";
import LiveAgentActivityPanel from "@/components/LiveAgentActivityPanel";
import AiStatusBanner from "@/components/AiStatusBanner";
import { useTheme } from "@/components/ThemeProvider";

const PRESET_COMPANIES = [
  { name: "Google", role: "Software Engineer", tier: "Tier-1 Tech" },
  { name: "Razorpay", role: "Backend Engineer", tier: "FinTech" },
  { name: "Stripe", role: "Full Stack Engineer", tier: "Payments" },
  { name: "Microsoft", role: "Systems Engineer", tier: "Cloud" },
  { name: "Amazon", role: "SDE-II (Cloud)", tier: "Distributed" },
  { name: "OpenAI", role: "AI / ML Engineer", tier: "AI Research" }
];

const COMMON_ROLES = [
  "Full Stack Engineer",
  "Backend Systems Engineer",
  "Frontend Engineer",
  "DevOps / Cloud SRE",
  "AI / ML Engineer"
];

export default function CareerInputPage() {
  const { theme } = useTheme();
  const isLight = theme === "light";

  const [githubUsername, setGithubUsername] = useState("");
  const [companyName, setCompanyName] = useState("");
  const [jobRole, setJobRole] = useState("Full Stack Engineer");
  const [jobDescription, setJobDescription] = useState("");
  const [loading, setLoading] = useState(false);
  const [currentStepIndex, setCurrentStepIndex] = useState(0);
  const [progressPercent, setProgressPercent] = useState(15);
  const [recentAnalyses, setRecentAnalyses] = useState<any[]>([]);
  const [showJdDrawer, setShowJdDrawer] = useState(false);
  const [showRoleMenu, setShowRoleMenu] = useState(false);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [liveRun, setLiveRun] = useState<AgentRunState | null>(null);

  const router = useRouter();

  useEffect(() => {
    fetchCareerHistory()
      .then((data) => setRecentAnalyses(data.slice(0, 4)))
      .catch((e) => console.log("History error", e));
  }, []);

  const steps = [
    "Analyzing GitHub profile, language breakdown & top repositories...",
    "Gathering target company interview rounds & tech stack intelligence...",
    "Computing 'Is It Your Type?' match score & cultural compatibility...",
    "Synthesizing Skill Ranking Matrix (Mastered vs Skill Gaps)...",
    "Generating tailored CV projects, STAR bullet points & interview defense scripts..."
  ];

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!githubUsername.trim() || !companyName.trim() || loading) return;

    setErrorMessage(null);
    setLiveRun(null);
    setLoading(true);
    setCurrentStepIndex(0);
    setProgressPercent(15);

    const cleanUser = githubUsername.trim().replace(/^https?:\/\/github\.com\//, "").replace(/\/$/, "");

    // Try v2 FastAPI LangGraph + SSE pipeline first
    try {
      const { run_id } = await startCareerAnalysisV2({
        github_username: cleanUser,
        company_name: companyName.trim(),
        job_role: jobRole.trim(),
        job_description: jobDescription.trim(),
      });

      setLiveRun({ id: run_id, status: "running", stages: [] });
      await new Promise<void>((resolve, reject) => {
        const unsub = subscribeToRunStream(
          run_id,
          (run) => {
            setLiveRun(run);
            if (run.status === "completed") {
              unsub();
              resolve();
            } else if (run.status === "failed") {
              unsub();
              reject(new Error(run.error_message || "Agent workflow failed."));
            }
          },
          (err) => {
            unsub();
            reject(err);
          }
        );
      });
      try {
        const v2Rep = await fetchV2Report(run_id);
        const mapped = mapV2ReportToCareerView(v2Rep);
        if (typeof window !== "undefined") {
          localStorage.setItem(`career_analysis_${run_id}`, JSON.stringify(mapped));
        }
      } catch {
        // Fallback handled on detail page
      }
      router.push(`/career/${run_id}`);
      return;
    } catch {
      // Fallback to Next.js serverless /api/career/analyze if FastAPI v2 backend is offline
      setLiveRun(null);
    }

    const stepInterval = setInterval(() => {
      setCurrentStepIndex((prev) => {
        const next = prev < steps.length - 1 ? prev + 1 : prev;
        setProgressPercent(Math.min(95, Math.round(((next + 1) / steps.length) * 100)));
        return next;
      });
    }, 1400);

    try {
      const data = await analyzeCareerProfile({
        github_username: cleanUser,
        company_name: companyName.trim(),
        job_role: jobRole.trim(),
        job_description: jobDescription.trim()
      });
      clearInterval(stepInterval);
      setProgressPercent(100);
      router.push(`/career/${data.id}`);
    } catch (err: any) {
      clearInterval(stepInterval);
      setErrorMessage(
        err.message || "Failed to analyze career profile. Please verify the GitHub username and try again."
      );
      setLoading(false);
    }
  };

  const applyPreset = (preset: (typeof PRESET_COMPANIES)[0]) => {
    setCompanyName(preset.name);
    setJobRole(preset.role);
  };

  const cleanHandle = githubUsername
    .trim()
    .replace(/^https?:\/\/github\.com\//, "")
    .replace(/\/$/, "");

  const cardClass = isLight
    ? "bg-white border-[#DDEBE1] text-[#183B2B] shadow-[0_1px_3px_rgba(24,59,43,0.04),0_6px_16px_rgba(24,59,43,0.03)]"
    : "bg-[#141C30] border-[#29334D] text-[#F8FAFC] shadow-[0_2px_12px_rgba(0,0,0,0.2)]";

  const inputClass = isLight
    ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B] placeholder-[#607568]/70 focus:bg-white focus:border-[#39865A] focus:ring-2 focus:ring-[#BBE7C9]/60"
    : "bg-[#0B1020] border-[#29334D] text-[#F8FAFC] placeholder-[#94A3B8]/60 focus:border-[#6366F1] focus:ring-2 focus:ring-[#6366F1]/25";

  const mutedText = isLight ? "text-[#607568]" : "text-[#94A3B8]";

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-10 pb-24 space-y-10 animate-fadeIn">
      <AiStatusBanner />
      {/* 1. Hero Header */}
      <section className="text-center space-y-4 max-w-3xl mx-auto">
        <div
          className={`inline-flex items-center gap-2 px-3 py-1 rounded-lg border text-xs font-medium ${
            isLight
              ? "bg-[#D1FAE5]/70 border-[#BBE7C9] text-[#183B2B]"
              : "bg-[#141C30] border-[#29334D] text-[#CBD5E1]"
          }`}
        >
          <span
            className={`w-1.5 h-1.5 rounded-full ${
              isLight ? "bg-[#39865A]" : "bg-[#60A5FA]"
            }`}
          />
          <span>GitHub Career &amp; CV Re-Engineering</span>
          <span className={isLight ? "text-[#39865A] font-semibold" : "text-[#A78BFA] font-semibold"}>
            v3.4
          </span>
        </div>

        <h1
          className={`text-3xl sm:text-4xl font-semibold tracking-tight leading-snug ${
            isLight ? "text-[#183B2B]" : "text-[#F8FAFC]"
          }`}
        >
          Match your GitHub with any target company.{" "}
          <span className={isLight ? "text-[#39865A]" : "text-[#A78BFA]"}>
            Build tailored CV projects &amp; interview prep.
          </span>
        </h1>

        <p className={`text-sm sm:text-base max-w-2xl mx-auto leading-relaxed ${mutedText}`}>
          Enter your GitHub profile and target company. Reset Path evaluates your code mastery,
          calculates company compatibility, maps interview rounds, and builds customized STAR
          resume bullets.
        </p>

        <div className="flex flex-wrap items-center justify-center gap-2.5 pt-1 text-xs font-medium">
          {[
            { icon: <Zap className="w-3.5 h-3.5" />, label: "Direct GitHub Telemetry" },
            { icon: <Target className="w-3.5 h-3.5" />, label: "ATS Keyword Scoring" },
            { icon: <ShieldCheck className="w-3.5 h-3.5" />, label: "No Token Required" }
          ].map((item) => (
            <div
              key={item.label}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border ${
                isLight
                  ? "bg-white border-[#DDEBE1] text-[#183B2B]"
                  : "bg-[#141C30] border-[#29334D] text-[#CBD5E1]"
              }`}
            >
              <span className={isLight ? "text-[#39865A]" : "text-[#60A5FA]"}>{item.icon}</span>
              <span>{item.label}</span>
            </div>
          ))}
        </div>
      </section>

      {/* 2. Main Configuration Card */}
      <section className={`rounded-xl border overflow-hidden transition-colors duration-200 ${cardClass}`}>
        {/* Card Header */}
        <div
          className={`px-6 py-4 border-b flex flex-wrap items-center justify-between gap-3 ${
            isLight ? "bg-[#F4FAF6]/70 border-[#DDEBE1]" : "bg-[#0B1020]/50 border-[#29334D]"
          }`}
        >
          <div>
            <h2 className="text-sm font-semibold tracking-tight">
              Profile &amp; Target Specification
            </h2>
            <p className={`text-xs mt-0.5 ${mutedText}`}>
              Provide a public GitHub handle and target organization to generate your dossier
            </p>
          </div>

          <div className={`inline-flex items-center gap-1.5 text-xs font-medium ${mutedText}`}>
            <Clock className="w-3.5 h-3.5" />
            <span>Est. ~5s</span>
          </div>
        </div>

        {/* Form Body */}
        <form onSubmit={handleSubmit} className="p-6 sm:p-8 space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            {/* GitHub Username */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label
                  htmlFor="github-username-input"
                  className="text-xs font-semibold flex items-center gap-1.5"
                >
                  <Github className={`w-3.5 h-3.5 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
                  <span>GitHub Username or URL</span>
                </label>
                <span className={`text-[11px] ${mutedText}`}>Public profile</span>
              </div>

              <div className="relative">
                <input
                  id="github-username-input"
                  type="text"
                  value={githubUsername}
                  onChange={(e) => setGithubUsername(e.target.value)}
                  placeholder="e.g. PRUDHVI0143 or torvalds"
                  className={`w-full rounded-lg px-3.5 py-2.5 text-sm border transition-all duration-150 focus:outline-none ${
                    cleanHandle ? "pr-36" : ""
                  } ${inputClass}`}
                  required
                />

                {cleanHandle && (
                  <div
                    className={`absolute right-2 top-1/2 -translate-y-1/2 flex items-center gap-1.5 px-2 py-1 rounded-md text-xs font-medium border max-w-[132px] ${
                      isLight
                        ? "bg-[#D1FAE5]/80 border-[#BBE7C9] text-[#183B2B]"
                        : "bg-[#6366F1]/15 border-[#6366F1]/30 text-[#CBD5E1]"
                    }`}
                  >
                    <img
                      src={`https://github.com/${cleanHandle}.png`}
                      alt="avatar"
                      className="w-4 h-4 rounded-full shrink-0"
                      onError={(e) => ((e.target as HTMLElement).style.display = "none")}
                    />
                    <span className="truncate">@{cleanHandle}</span>
                  </div>
                )}
              </div>

              <div className={`flex items-center gap-2 text-xs ${mutedText}`}>
                <span>Try:</span>
                <button
                  type="button"
                  onClick={() => setGithubUsername("PRUDHVI0143")}
                  className={`font-medium hover:underline ${
                    isLight ? "text-[#39865A]" : "text-[#60A5FA]"
                  }`}
                >
                  PRUDHVI0143
                </button>
                <span>·</span>
                <button
                  type="button"
                  onClick={() => setGithubUsername("octocat")}
                  className={`font-medium hover:underline ${
                    isLight ? "text-[#39865A]" : "text-[#60A5FA]"
                  }`}
                >
                  octocat
                </button>
              </div>
            </div>

            {/* Target Company */}
            <div className="space-y-2">
              <div className="flex items-center justify-between">
                <label
                  htmlFor="target-company-input"
                  className="text-xs font-semibold flex items-center gap-1.5"
                >
                  <Building2 className={`w-3.5 h-3.5 ${isLight ? "text-[#39865A]" : "text-[#A78BFA]"}`} />
                  <span>Target Company</span>
                </label>
                <span className={`text-[11px] ${mutedText}`}>Organization</span>
              </div>

              <div className="relative">
                <input
                  id="target-company-input"
                  type="text"
                  value={companyName}
                  onChange={(e) => setCompanyName(e.target.value)}
                  placeholder="e.g. Google, Stripe, Razorpay, Amazon"
                  className={`w-full rounded-lg px-3.5 py-2.5 pr-9 text-sm border transition-all duration-150 focus:outline-none ${inputClass}`}
                  required
                />
                {companyName && (
                  <button
                    type="button"
                    onClick={() => setCompanyName("")}
                    aria-label="Clear target company"
                    className={`absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded-md transition-colors ${
                      isLight
                        ? "text-[#607568] hover:text-[#183B2B]"
                        : "text-[#94A3B8] hover:text-[#F8FAFC]"
                    }`}
                  >
                    <X className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>

              <p className={`text-xs ${mutedText}`}>
                Maps interview rounds &amp; engineering benchmarks
              </p>
            </div>
          </div>

          {/* Target Role with Interactive Dropdown + Quick Pills */}
          <div className="space-y-2 relative">
            <div className="flex items-center justify-between">
              <label
                htmlFor="target-role-input"
                className="text-xs font-semibold flex items-center gap-1.5"
              >
                <Briefcase className={`w-3.5 h-3.5 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
                <span>Target Role / Position</span>
              </label>
              <span className={`text-[11px] ${mutedText}`}>Engineering track</span>
            </div>

            <div className="relative">
              <input
                id="target-role-input"
                type="text"
                value={jobRole}
                onChange={(e) => setJobRole(e.target.value)}
                placeholder="e.g. Senior Full Stack Engineer"
                className={`w-full rounded-lg px-3.5 py-2.5 pr-10 text-sm border transition-all duration-150 focus:outline-none ${inputClass}`}
                required
              />
              <button
                type="button"
                onClick={() => setShowRoleMenu((v) => !v)}
                aria-label="Toggle role presets"
                className={`absolute right-2.5 top-1/2 -translate-y-1/2 p-1 rounded-md transition-colors ${
                  isLight
                    ? "text-[#607568] hover:bg-[#D1FAE5] hover:text-[#183B2B]"
                    : "text-[#94A3B8] hover:bg-[#1A243D] hover:text-[#F8FAFC]"
                }`}
              >
                <ChevronDown className="w-4 h-4" />
              </button>

              {showRoleMenu && (
                <div
                  className={`absolute right-0 left-0 mt-1.5 z-20 rounded-xl border p-1.5 shadow-lg animate-fadeIn ${
                    isLight
                      ? "bg-white border-[#DDEBE1]"
                      : "bg-[#141C30] border-[#29334D]"
                  }`}
                >
                  {COMMON_ROLES.map((role) => (
                    <button
                      key={role}
                      type="button"
                      onClick={() => {
                        setJobRole(role);
                        setShowRoleMenu(false);
                      }}
                      className={`w-full text-left px-3 py-2 rounded-lg text-xs font-medium flex items-center justify-between transition-colors ${
                        jobRole.toLowerCase() === role.toLowerCase()
                          ? isLight
                            ? "bg-[#D1FAE5] text-[#183B2B] font-semibold"
                            : "bg-[#6366F1]/20 text-[#F8FAFC] font-semibold"
                          : isLight
                          ? "text-[#183B2B] hover:bg-[#F4FAF6]"
                          : "text-[#CBD5E1] hover:bg-[#0B1020]"
                      }`}
                    >
                      <span>{role}</span>
                      {jobRole.toLowerCase() === role.toLowerCase() && (
                        <Check className="w-3.5 h-3.5" />
                      )}
                    </button>
                  ))}
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              {COMMON_ROLES.map((role) => {
                const active = jobRole.toLowerCase() === role.toLowerCase();
                return (
                  <button
                    type="button"
                    key={role}
                    onClick={() => setJobRole(role)}
                    className={`text-xs px-2.5 py-1 rounded-lg border transition-all duration-150 font-medium ${
                      active
                        ? isLight
                          ? "bg-[#D1FAE5] border-[#BBE7C9] text-[#183B2B] font-semibold"
                          : "bg-[#6366F1]/20 border-[#6366F1]/50 text-[#F8FAFC] font-semibold"
                        : isLight
                        ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#607568] hover:text-[#183B2B] hover:border-[#BBE7C9]"
                        : "bg-[#0B1020] border-[#29334D] text-[#94A3B8] hover:text-[#F8FAFC] hover:border-[#6366F1]/40"
                    }`}
                  >
                    {role}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Quick Company Presets */}
          <div className="space-y-2.5 pt-1">
            <div className="flex items-center justify-between">
              <span className={`text-xs font-semibold ${mutedText}`}>
                Quick Company Presets
              </span>
              <span className={`text-[11px] ${mutedText}`}>1-click fill</span>
            </div>

            <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
              {PRESET_COMPANIES.map((preset) => {
                const isSelected = companyName.toLowerCase() === preset.name.toLowerCase();
                return (
                  <button
                    type="button"
                    key={preset.name}
                    onClick={() => applyPreset(preset)}
                    className={`p-3.5 rounded-xl border text-left transition-all duration-150 flex flex-col justify-between gap-2 ${
                      isSelected
                        ? isLight
                          ? "bg-[#D1FAE5]/55 border-[#39865A]"
                          : "bg-[#6366F1]/15 border-[#6366F1]"
                        : isLight
                        ? "bg-[#F4FAF6]/70 border-[#DDEBE1] hover:bg-white hover:border-[#BBE7C9]"
                        : "bg-[#0B1020]/70 border-[#29334D] hover:bg-[#1A243D] hover:border-[#6366F1]/50"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-sm">{preset.name}</span>
                      <span
                        className={`text-[10px] font-medium px-2 py-0.5 rounded-md ${
                          isLight
                            ? "bg-white border border-[#DDEBE1] text-[#607568]"
                            : "bg-[#141C30] border border-[#29334D] text-[#94A3B8]"
                        }`}
                      >
                        {preset.tier}
                      </span>
                    </div>

                    <div className="flex items-center justify-between gap-2">
                      <span className={`text-xs truncate ${mutedText}`}>{preset.role}</span>
                      {isSelected && (
                        <Check
                          className={`w-3.5 h-3.5 shrink-0 ${
                            isLight ? "text-[#39865A]" : "text-[#60A5FA]"
                          }`}
                        />
                      )}
                    </div>
                  </button>
                );
              })}
            </div>
          </div>

          {/* Optional Job Description Drawer */}
          <div
            className={`pt-2 border-t ${
              isLight ? "border-[#DDEBE1]" : "border-[#29334D]"
            }`}
          >
            <button
              type="button"
              onClick={() => setShowJdDrawer(!showJdDrawer)}
              className={`flex items-center justify-between w-full py-1.5 text-xs font-medium transition-colors ${
                isLight ? "text-[#183B2B] hover:text-[#39865A]" : "text-[#CBD5E1] hover:text-[#F8FAFC]"
              }`}
            >
              <span className="flex items-center gap-2">
                <FileText className={`w-3.5 h-3.5 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
                <span>Target Job Description (Optional)</span>
                <span
                  className={`px-2 py-0.5 rounded-md text-[10px] font-medium ${
                    isLight
                      ? "bg-[#D1FAE5] text-[#183B2B]"
                      : "bg-[#6366F1]/20 text-[#A78BFA]"
                  }`}
                >
                  Improves accuracy
                </span>
              </span>
              <span className={`inline-flex items-center gap-1 text-xs ${mutedText}`}>
                <span>{showJdDrawer ? "Hide" : "Add JD"}</span>
                {showJdDrawer ? (
                  <ChevronUp className="w-3.5 h-3.5" />
                ) : (
                  <ChevronDown className="w-3.5 h-3.5" />
                )}
              </span>
            </button>

            {showJdDrawer && (
              <div className="mt-2.5 space-y-1.5 animate-fadeIn">
                <textarea
                  rows={3}
                  value={jobDescription}
                  onChange={(e) => setJobDescription(e.target.value)}
                  placeholder="Paste job requirements, required stack (e.g. AWS, Kubernetes, Redis), or seniority expectations..."
                  className={`w-full rounded-lg p-3.5 text-xs leading-relaxed border resize-none focus:outline-none transition-all duration-150 ${inputClass}`}
                />
                <div className={`flex justify-between text-[11px] ${mutedText}`}>
                  <span>Extracts company-specific keywords for ATS alignment</span>
                  <span>{jobDescription.length} characters</span>
                </div>
              </div>
            )}
          </div>

          {/* Inline Error */}
          {errorMessage && (
            <div
              role="alert"
              className={`flex items-start justify-between gap-3 p-3.5 rounded-lg border text-xs animate-fadeIn ${
                isLight
                  ? "bg-rose-50 border-rose-200 text-rose-800"
                  : "bg-rose-950/40 border-rose-500/30 text-rose-200"
              }`}
            >
              <div className="flex items-start gap-2">
                <AlertCircle className="w-4 h-4 text-rose-500 shrink-0 mt-0.5" />
                <span className="leading-relaxed">{errorMessage}</span>
              </div>
              <button
                type="button"
                onClick={() => setErrorMessage(null)}
                aria-label="Dismiss error"
                className="text-rose-400 hover:text-rose-300 shrink-0"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          )}

          {/* Submit / Progress */}
          {loading && liveRun ? (
            <LiveAgentActivityPanel stages={liveRun.stages} overallStatus={liveRun.status} />
          ) : loading ? (
            <div
              className={`p-5 rounded-xl border space-y-4 animate-fadeIn ${
                isLight
                  ? "bg-[#F4FAF6] border-[#BBE7C9] text-[#183B2B]"
                  : "bg-[#0B1020] border-[#29334D] text-[#F8FAFC]"
              }`}
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center gap-2 text-xs font-semibold">
                  <Loader2
                    className={`w-4 h-4 animate-spin ${
                      isLight ? "text-[#39865A]" : "text-[#60A5FA]"
                    }`}
                  />
                  <span>Analyzing GitHub Profile &amp; Company Fit...</span>
                </div>
                <span
                  className={`text-xs font-mono font-semibold ${
                    isLight ? "text-[#39865A]" : "text-[#A78BFA]"
                  }`}
                >
                  {progressPercent}%
                </span>
              </div>

              <div
                className={`w-full h-1.5 rounded-full overflow-hidden ${
                  isLight ? "bg-[#DDEBE1]" : "bg-[#29334D]"
                }`}
              >
                <div
                  className={`h-full transition-all duration-500 ease-out ${
                    isLight ? "bg-[#39865A]" : "bg-[#6366F1]"
                  }`}
                  style={{ width: `${progressPercent}%` }}
                />
              </div>

              <div className="space-y-2 pt-1">
                {steps.map((stepLabel, idx) => {
                  const isDone = idx < currentStepIndex;
                  const isCurrent = idx === currentStepIndex;
                  return (
                    <div
                      key={idx}
                      className={`flex items-center gap-2.5 text-xs transition-opacity ${
                        isDone
                          ? isLight
                            ? "text-[#39865A] font-medium"
                            : "text-[#60A5FA] font-medium"
                          : isCurrent
                          ? "font-semibold"
                          : `${mutedText} opacity-60`
                      }`}
                    >
                      {isDone ? (
                        <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                      ) : isCurrent ? (
                        <Loader2 className="w-3.5 h-3.5 shrink-0 animate-spin" />
                      ) : (
                        <span
                          className={`w-3.5 h-3.5 shrink-0 rounded-full border ${
                            isLight ? "border-[#DDEBE1]" : "border-[#29334D]"
                          }`}
                        />
                      )}
                      <span>{stepLabel}</span>
                    </div>
                  );
                })}
              </div>
            </div>
          ) : (
            <button
              type="submit"
              className={`w-full py-3 px-5 rounded-lg font-semibold text-sm flex items-center justify-center gap-2 transition-colors duration-200 group ${
                isLight
                  ? "bg-[#39865A] hover:bg-[#2F714B] text-white"
                  : "bg-[#6366F1] hover:bg-[#5558E6] text-white"
              }`}
            >
              <span>Analyze Compatibility &amp; Build Tailored CV Prep</span>
              <ArrowRight className="w-4 h-4 transition-transform duration-150 group-hover:translate-x-0.5" />
            </button>
          )}
        </form>
      </section>

      {/* 3. Feature Summary Cards */}
      <section className="grid grid-cols-1 md:grid-cols-3 gap-5">
        {[
          {
            icon: <TrendingUp className="w-5 h-5" />,
            tag: "Compatibility",
            title: "\"Is It Your Type?\" Fit Score",
            desc: "Evaluates your GitHub activity, primary languages, and repository depth against the target company's engineering bar.",
            bullets: ["Repo Depth Index", "Language Diversity", "Commit Velocity"]
          },
          {
            icon: <Layers className="w-5 h-5" />,
            tag: "Interview Prep",
            title: "Company Interview Rounds",
            desc: "Structured breakdown of expected interview stages including OA, DSA, system design, CV deep-dive, and behavioral.",
            bullets: ["5-Stage Pipeline", "System Design HLD", "Behavioral STAR"]
          },
          {
            icon: <Code2 className="w-5 h-5" />,
            tag: "CV Builder",
            title: "Tailored Projects & Script",
            desc: "Recommends portfolio projects aligned to the company, with copy-ready STAR resume bullets and interview defense scripts.",
            bullets: ["Architecture Specs", "1-Click CV Injection", "Defense Scripts"]
          }
        ].map((card) => (
          <div
            key={card.title}
            className={`p-5 rounded-xl border space-y-3.5 transition-all duration-200 ${cardClass}`}
          >
            <div className="flex items-center justify-between">
              <div
                className={`p-2 rounded-lg border ${
                  isLight
                    ? "bg-[#D1FAE5]/70 border-[#BBE7C9] text-[#39865A]"
                    : "bg-[#0B1020] border-[#29334D] text-[#60A5FA]"
                }`}
              >
                {card.icon}
              </div>
              <span
                className={`text-[11px] font-medium px-2 py-0.5 rounded-md ${
                  isLight
                    ? "bg-[#F4FAF6] text-[#607568] border border-[#DDEBE1]"
                    : "bg-[#0B1020] text-[#94A3B8] border border-[#29334D]"
                }`}
              >
                {card.tag}
              </span>
            </div>

            <div className="space-y-1">
              <h3 className="text-base font-semibold tracking-tight">{card.title}</h3>
              <p className={`text-xs leading-relaxed ${mutedText}`}>{card.desc}</p>
            </div>

            <div
              className={`pt-3 border-t flex flex-wrap gap-1.5 text-[11px] ${
                isLight ? "border-[#DDEBE1]" : "border-[#29334D]"
              }`}
            >
              {card.bullets.map((b) => (
                <span
                  key={b}
                  className={`px-2 py-0.5 rounded-md ${
                    isLight
                      ? "bg-[#F4FAF6] text-[#183B2B] border border-[#DDEBE1]"
                      : "bg-[#0B1020] text-[#CBD5E1] border border-[#29334D]"
                  }`}
                >
                  {b}
                </span>
              ))}
            </div>
          </div>
        ))}
      </section>

      {/* 4. Recent Analyses */}
      {recentAnalyses.length > 0 && (
        <section className="space-y-4">
          <div
            className={`flex items-center justify-between pb-2.5 border-b ${
              isLight ? "border-[#DDEBE1]" : "border-[#29334D]"
            }`}
          >
            <div className="flex items-center gap-2">
              <Clock className={`w-4 h-4 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
              <h3 className="text-sm font-semibold">Recent Analysis Dossiers</h3>
            </div>
            <button
              type="button"
              onClick={() => router.push("/history")}
              className={`text-xs font-medium inline-flex items-center gap-1 hover:underline ${
                isLight ? "text-[#39865A]" : "text-[#60A5FA]"
              }`}
            >
              <span>View all</span>
              <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-4">
            {recentAnalyses.map((item) => (
              <button
                type="button"
                key={item.id}
                onClick={() => router.push(`/career/${item.id}`)}
                className={`p-4 rounded-xl border text-left transition-all duration-150 flex flex-col justify-between gap-3 group ${
                  isLight
                    ? "bg-white border-[#DDEBE1] hover:border-[#39865A]"
                    : "bg-[#141C30] border-[#29334D] hover:border-[#6366F1]"
                }`}
              >
                <div className="space-y-1 w-full">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-sm truncate">{item.company_name}</span>
                    <span
                      className={`text-[11px] font-semibold px-2 py-0.5 rounded-md shrink-0 ${
                        isLight
                          ? "bg-[#D1FAE5] text-[#183B2B]"
                          : "bg-[#6366F1]/20 text-[#A78BFA]"
                      }`}
                    >
                      {item.match_score}%
                    </span>
                  </div>
                  <div className={`text-xs truncate ${mutedText}`}>{item.job_role}</div>
                </div>

                <div
                  className={`pt-2.5 w-full border-t flex items-center justify-between text-[11px] ${
                    isLight ? "border-[#DDEBE1]" : "border-[#29334D]"
                  } ${mutedText}`}
                >
                  <span className="flex items-center gap-1 truncate">
                    <Github className="w-3 h-3 shrink-0" />
                    <span className="truncate">@{item.github_username}</span>
                  </span>
                  <span
                    className={`font-medium shrink-0 ${
                      isLight ? "text-[#39865A]" : "text-[#60A5FA]"
                    }`}
                  >
                    Open →
                  </span>
                </div>
              </button>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
