"use client";

import React, { useState, useEffect } from "react";
import {
  HelpCircle,
  X,
  Github,
  Building2,
  Mic,
  FileText,
  Target,
  Bot,
  Layers,
  Cpu,
  Terminal,
  Lock
} from "lucide-react";
import { useTheme } from "./ThemeProvider";

export default function QuickGuideModal() {
  const [isOpen, setIsOpen] = useState(false);
  const [activeTab, setActiveTab] = useState<"architecture" | "pipeline" | "specs">("architecture");
  const { theme } = useTheme();
  const isLight = theme === "light";

  useEffect(() => {
    if (!isOpen) return;
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setIsOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isOpen]);

  const pipelineSteps = [
    {
      step: "01",
      icon: <Github className="w-4 h-4" />,
      title: "GitHub Ingestion & Repository Parsing",
      desc: "Connect your public GitHub username. Reset Path analyzes repositories, language distributions, and system engineering complexity.",
      tag: "Live Ingest"
    },
    {
      step: "02",
      icon: <Building2 className="w-4 h-4" />,
      title: "Target Company Intelligence Alignment",
      desc: "Maps your repositories against hiring rubrics and interview loop structures of top tech companies.",
      tag: "JD Matching"
    },
    {
      step: "03",
      icon: <Target className="w-4 h-4" />,
      title: "ATS Keyword Scanner & 5-Axis Radar",
      desc: "Simulates enterprise screening filters to identify missing keywords and calculate your 5-axis competency radar score.",
      tag: "Screening Audit"
    },
    {
      step: "04",
      icon: <Mic className="w-4 h-4" />,
      title: "AI Voice Mock Interview & STAR Defense",
      desc: "Practice defending your code in interactive mock interviews with follow-ups on system bottlenecks and trade-offs.",
      tag: "Audio Simulation"
    }
  ];

  const engineFeatures = [
    {
      icon: <Target className="w-4 h-4" />,
      title: "5-Axis Company Radar",
      badge: "Benchmarking",
      desc: "Evaluates your code footprint across Architecture, System Design, Testing & CI/CD, Stack Alignment, and Domain Mastery."
    },
    {
      icon: <Cpu className="w-4 h-4" />,
      title: "ATS Parser Engine",
      badge: "Pass Rate",
      desc: "Simulates applicant screening filters to reveal exact missing tech keywords and allows 1-click CV injection."
    },
    {
      icon: <Bot className="w-4 h-4" />,
      title: "AI Voice Mock Interviewer",
      badge: "Speech API",
      desc: "Generates tailored multi-round interview questions targeting your specific GitHub projects with STAR scoring."
    },
    {
      icon: <FileText className="w-4 h-4" />,
      title: "Classic ATS Resume Studio",
      badge: "Export Ready",
      desc: "Builds clean single-column machine-readable resumes with bullet points quantified by impact metrics."
    }
  ];

  const systemSpecs = [
    { label: "Platform Version", value: "Reset Path v3.4" },
    { label: "GitHub Ingestion API", value: "REST v3 Public Analyzer" },
    { label: "ATS Filter Algorithm", value: "Semantic & Exact Keyword Match" },
    { label: "Privacy Standard", value: "Client-Safe, Zero Tokens Stored" },
    { label: "Interview Engine", value: "Project Defense & Rubric Scoring" },
    { label: "Export Formats", value: "ATS Markdown & Print PDF" }
  ];

  return (
    <>
      {/* Minimal Floating Guide Button */}
      <button
        type="button"
        onClick={() => setIsOpen(true)}
        aria-label="Quick Guide"
        className={`fixed right-4 sm:right-6 bottom-4 sm:bottom-6 z-40 px-3.5 py-2 rounded-lg flex items-center gap-2 text-xs font-semibold border transition-all duration-200 shadow-sm ${
          isLight
            ? "bg-white text-[#183B2B] border-[#DDEBE1] hover:bg-[#F4FAF6] hover:border-[#BBE7C9]"
            : "bg-[#141C30] text-[#F8FAFC] border-[#29334D] hover:bg-[#1A243D] hover:border-[#6366F1]/60"
        }`}
      >
        <HelpCircle className={`w-4 h-4 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
        <span>Quick Guide</span>
      </button>

      {/* Modal */}
      {isOpen && (
        <div
          onClick={() => setIsOpen(false)}
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fadeIn"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            role="dialog"
            aria-modal="true"
            aria-label="About Reset Path"
            className={`w-full max-w-2xl max-h-[88vh] overflow-y-auto rounded-xl border transition-all shadow-lg ${
              isLight
                ? "bg-white text-[#183B2B] border-[#DDEBE1]"
                : "bg-[#141C30] text-[#F8FAFC] border-[#29334D]"
            }`}
          >
            <div className="p-6 space-y-5">
              {/* Header */}
              <div
                className={`flex items-center justify-between pb-4 border-b ${
                  isLight ? "border-[#DDEBE1]" : "border-[#29334D]"
                }`}
              >
                <div>
                  <div className="flex items-center gap-2">
                    <h3 className="text-lg font-semibold tracking-tight">About Reset Path</h3>
                    <span
                      className={`text-[11px] font-medium px-2 py-0.5 rounded-md ${
                        isLight
                          ? "bg-[#D1FAE5] text-[#183B2B]"
                          : "bg-[#6366F1]/20 text-[#A78BFA]"
                      }`}
                    >
                      v3.4
                    </span>
                  </div>
                  <p className={`text-xs mt-0.5 ${isLight ? "text-[#607568]" : "text-[#94A3B8]"}`}>
                    GitHub-powered CV rebuilding and interview preparation platform
                  </p>
                </div>

                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  aria-label="Close guide"
                  className={`p-1.5 rounded-lg transition-colors ${
                    isLight
                      ? "hover:bg-[#F4FAF6] text-[#607568]"
                      : "hover:bg-[#1A243D] text-[#94A3B8]"
                  }`}
                >
                  <X className="w-4 h-4" />
                </button>
              </div>

              {/* Segmented Tabs */}
              <div
                className={`flex rounded-lg p-1 border ${
                  isLight ? "bg-[#F4FAF6] border-[#DDEBE1]" : "bg-[#0B1020] border-[#29334D]"
                }`}
              >
                {[
                  { id: "architecture", label: "Core Features", icon: <Layers className="w-3.5 h-3.5" /> },
                  { id: "pipeline", label: "4-Step Process", icon: <Cpu className="w-3.5 h-3.5" /> },
                  { id: "specs", label: "Specifications", icon: <Terminal className="w-3.5 h-3.5" /> }
                ].map((tab) => {
                  const active = activeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      onClick={() => setActiveTab(tab.id as typeof activeTab)}
                      className={`flex-1 py-1.5 px-3 text-xs font-medium rounded-md transition-all duration-150 flex items-center justify-center gap-1.5 ${
                        active
                          ? isLight
                            ? "bg-white text-[#183B2B] shadow-xs border border-[#DDEBE1] font-semibold"
                            : "bg-[#6366F1] text-white font-semibold"
                          : isLight
                          ? "text-[#607568] hover:text-[#183B2B]"
                          : "text-[#94A3B8] hover:text-[#F8FAFC]"
                      }`}
                    >
                      {tab.icon}
                      <span>{tab.label}</span>
                    </button>
                  );
                })}
              </div>

              {/* Tab 1 */}
              {activeTab === "architecture" && (
                <div className="space-y-4 animate-fadeIn">
                  <div
                    className={`p-4 rounded-xl border text-xs leading-relaxed ${
                      isLight
                        ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B]"
                        : "bg-[#0B1020] border-[#29334D] text-[#CBD5E1]"
                    }`}
                  >
                    <p className="font-semibold text-sm mb-1">
                      Built Around Real Engineering Work
                    </p>
                    <p className={isLight ? "text-[#607568]" : "text-[#94A3B8]"}>
                      Reset Path benchmarks your public GitHub repositories against target company
                      engineering expectations, simulates ATS screening, and prepares tailored STAR
                      talking points for interviews.
                    </p>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    {engineFeatures.map((f, idx) => (
                      <div
                        key={idx}
                        className={`p-3.5 rounded-xl border space-y-1.5 ${
                          isLight
                            ? "bg-white border-[#DDEBE1]"
                            : "bg-[#0B1020] border-[#29334D]"
                        }`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <div className="flex items-center gap-2">
                            <span className={isLight ? "text-[#39865A]" : "text-[#60A5FA]"}>
                              {f.icon}
                            </span>
                            <span className="font-semibold text-xs">{f.title}</span>
                          </div>
                          <span
                            className={`text-[10px] font-medium px-2 py-0.5 rounded-md ${
                              isLight
                                ? "bg-[#D1FAE5] text-[#183B2B]"
                                : "bg-[#141C30] text-[#94A3B8] border border-[#29334D]"
                            }`}
                          >
                            {f.badge}
                          </span>
                        </div>
                        <p className={`text-xs leading-relaxed ${isLight ? "text-[#607568]" : "text-[#94A3B8]"}`}>
                          {f.desc}
                        </p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tab 2 */}
              {activeTab === "pipeline" && (
                <div className="space-y-2.5 animate-fadeIn">
                  {pipelineSteps.map((s, idx) => (
                    <div
                      key={idx}
                      className={`p-3.5 rounded-xl border flex items-start gap-3 ${
                        isLight
                          ? "bg-[#F4FAF6] border-[#DDEBE1]"
                          : "bg-[#0B1020] border-[#29334D]"
                      }`}
                    >
                      <div
                        className={`shrink-0 w-8 h-8 rounded-lg flex items-center justify-center font-mono font-semibold text-xs border ${
                          isLight
                            ? "bg-white text-[#39865A] border-[#DDEBE1]"
                            : "bg-[#141C30] text-[#60A5FA] border-[#29334D]"
                        }`}
                      >
                        {s.step}
                      </div>
                      <div className="space-y-1 text-xs min-w-0 flex-1">
                        <div className="flex items-center justify-between gap-2">
                          <div className="font-semibold truncate">{s.title}</div>
                          <span
                            className={`text-[10px] font-medium px-2 py-0.5 rounded-md shrink-0 ${
                              isLight
                                ? "bg-[#D1FAE5] text-[#183B2B]"
                                : "bg-[#6366F1]/20 text-[#A78BFA]"
                            }`}
                          >
                            {s.tag}
                          </span>
                        </div>
                        <p className={`leading-relaxed ${isLight ? "text-[#607568]" : "text-[#94A3B8]"}`}>
                          {s.desc}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
              )}

              {/* Tab 3 */}
              {activeTab === "specs" && (
                <div className="space-y-3 animate-fadeIn">
                  <div
                    className={`rounded-xl border overflow-hidden ${
                      isLight ? "border-[#DDEBE1] bg-white" : "border-[#29334D] bg-[#0B1020]"
                    }`}
                  >
                    <table className="w-full text-left text-xs">
                      <tbody className={`divide-y ${isLight ? "divide-[#DDEBE1]" : "divide-[#29334D]"}`}>
                        {systemSpecs.map((spec, idx) => (
                          <tr key={idx}>
                            <td className={`p-3 font-medium ${isLight ? "text-[#607568]" : "text-[#94A3B8]"}`}>
                              {spec.label}
                            </td>
                            <td
                              className={`p-3 font-medium text-right ${
                                isLight ? "text-[#183B2B]" : "text-[#60A5FA]"
                              }`}
                            >
                              {spec.value}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>

                  <div
                    className={`p-3.5 rounded-xl border text-xs flex items-center gap-2.5 ${
                      isLight
                        ? "bg-[#D1FAE5]/60 border-[#BBE7C9] text-[#183B2B]"
                        : "bg-[#6366F1]/10 border-[#6366F1]/30 text-[#CBD5E1]"
                    }`}
                  >
                    <Lock className={`w-4 h-4 shrink-0 ${isLight ? "text-[#39865A]" : "text-[#A78BFA]"}`} />
                    <span>
                      No GitHub tokens or passwords required. Only public profile and repository data are analyzed.
                    </span>
                  </div>
                </div>
              )}

              {/* Footer */}
              <div className="pt-1">
                <button
                  type="button"
                  onClick={() => setIsOpen(false)}
                  className={`w-full py-2.5 rounded-lg font-semibold text-xs transition-colors duration-200 ${
                    isLight
                      ? "bg-[#39865A] hover:bg-[#2F714B] text-white"
                      : "bg-[#6366F1] hover:bg-[#5558E6] text-white"
                  }`}
                >
                  Close Guide
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
