"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { LayoutDashboard, CheckCircle2, FileCode2, Compass, ArrowRight, Activity } from "lucide-react";
import { fetchV2Health, fetchV2History } from "@/lib/v2-api";
import { useTheme } from "@/components/ThemeProvider";

export default function DashboardOverviewPage() {
  const { theme } = useTheme();
  const isLight = theme === "light";
  const mutedText = isLight ? "text-[#607568]" : "text-[#94A3B8]";

  const [health, setHealth] = useState<any>(null);
  const [reports, setReports] = useState<any[]>([]);

  useEffect(() => {
    fetchV2Health().then(setHealth).catch(() => setHealth(null));
    fetchV2History().then(setReports).catch(() => setReports([]));
  }, []);

  const latest = reports[0];

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-10 pb-24 space-y-8 animate-fadeIn">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div
            className={`p-2.5 rounded-xl border ${
              isLight
                ? "bg-[#D1FAE5]/70 border-[#BBE7C9] text-[#39865A]"
                : "bg-[#141C30] border-[#29334D] text-[#60A5FA]"
            }`}
          >
            <LayoutDashboard className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-tight">Reset Path 2.0 Dashboard</h1>
            <p className={`text-xs ${mutedText}`}>
              Understand your code. Discover your gaps. Build your future.
            </p>
          </div>
        </div>

        <span
          className={`text-xs font-medium px-3 py-1 rounded-lg border ${
            health
              ? isLight
                ? "bg-[#D1FAE5] border-[#BBE7C9] text-[#183B2B]"
                : "bg-[#6366F1]/20 border-[#6366F1]/40 text-[#A78BFA]"
              : isLight
              ? "bg-white border-[#DDEBE1] text-[#607568]"
              : "bg-[#141C30] border-[#29334D] text-[#94A3B8]"
          }`}
        >
          {health ? "v2 Backend Connected" : "v2 Backend Offline (Local Mode)"}
        </span>
      </div>

      {/* Key Metrics */}
      <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
        <div className="surface-card p-5 space-y-1">
          <div className={`text-xs font-medium ${mutedText}`}>Latest Alignment Score</div>
          <div className="text-2xl font-semibold">
            {latest ? `${latest.alignment_score}%` : "—"}
          </div>
          <div className={`text-[11px] ${mutedText}`}>
            {latest ? `${latest.company_name} · ${latest.job_role}` : "Run an analysis to compute"}
          </div>
        </div>

        <div className="surface-card p-5 space-y-1">
          <div className={`text-xs font-medium ${mutedText}`}>Verified Skills</div>
          <div className="text-2xl font-semibold flex items-center gap-2">
            <CheckCircle2 className={`w-5 h-5 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
            <span>{latest ? latest.verified_skills_count : 0}</span>
          </div>
          <div className={`text-[11px] ${mutedText}`}>Backed by source-code citations</div>
        </div>

        <div className="surface-card p-5 space-y-1">
          <div className={`text-xs font-medium ${mutedText}`}>Total v2 Analyses</div>
          <div className="text-2xl font-semibold flex items-center gap-2">
            <Activity className={`w-5 h-5 ${isLight ? "text-[#39865A]" : "text-[#A78BFA]"}`} />
            <span>{reports.length}</span>
          </div>
          <div className={`text-[11px] ${mutedText}`}>Stored in session history</div>
        </div>
      </div>

      {/* Quick Workspaces */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {[
          {
            href: "/",
            icon: <Activity className="w-4 h-4" />,
            title: "Run Career Analysis",
            desc: "Analyze GitHub repos, job descriptions, and generate verified CV bullets.",
          },
          {
            href: "/project-chat",
            icon: <FileCode2 className="w-4 h-4" />,
            title: "Chat with My Project",
            desc: "Ask questions about your code architecture with file & line citations.",
          },
          {
            href: "/coach",
            icon: <Compass className="w-4 h-4" />,
            title: "AI Career Coach",
            desc: "Get a personalized study roadmap and interview defense strategy.",
          },
        ].map((item) => (
          <Link
            key={item.href}
            href={item.href}
            className="surface-card p-5 flex flex-col justify-between gap-3 hover:border-[#6366F1]/50 transition-colors"
          >
            <div className="space-y-1.5">
              <div className="flex items-center gap-2 font-semibold text-sm">
                <span className={isLight ? "text-[#39865A]" : "text-[#60A5FA]"}>{item.icon}</span>
                <span>{item.title}</span>
              </div>
              <p className={`text-xs leading-relaxed ${mutedText}`}>{item.desc}</p>
            </div>
            <span
              className={`text-xs font-medium inline-flex items-center gap-1 ${
                isLight ? "text-[#39865A]" : "text-[#60A5FA]"
              }`}
            >
              Open <ArrowRight className="w-3.5 h-3.5" />
            </span>
          </Link>
        ))}
      </div>
    </div>
  );
}
