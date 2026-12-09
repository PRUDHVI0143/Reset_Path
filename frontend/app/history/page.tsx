"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { History, Search, ArrowRight, Clock, Loader2, Github, Building2 } from "lucide-react";
import { fetchCareerHistory } from "@/lib/api";
import { fetchV2History } from "@/lib/v2-api";
import { useTheme } from "@/components/ThemeProvider";

export default function HistoryPage() {
  const router = useRouter();
  const { theme } = useTheme();
  const isLight = theme === "light";

  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState<string>("");

  useEffect(() => {
    Promise.all([fetchV2History().catch(() => []), fetchCareerHistory().catch(() => [])])
      .then(([v2List, v1List]) => {
        const seen = new Set<string>();
        const merged: any[] = [];
        for (const item of [...v2List, ...v1List]) {
          if (!item?.id || seen.has(item.id)) continue;
          seen.add(item.id);
          merged.push({
            id: item.id,
            github_username: item.github_username || "",
            company_name: item.company_name || "Target Company",
            job_role: item.job_role || "Software Engineer",
            score: item.alignment_score ?? item.match_score ?? 0,
            verified_skills_count: item.verified_skills_count ?? null,
            created_at: item.created_at,
          });
        }
        setHistory(merged);
      })
      .finally(() => setLoading(false));
  }, []);

  const filteredHistory = history.filter((item) => {
    const q = searchQuery.toLowerCase();
    return (
      item.company_name.toLowerCase().includes(q) ||
      item.job_role.toLowerCase().includes(q) ||
      item.github_username.toLowerCase().includes(q)
    );
  });

  const mutedText = isLight ? "text-[#607568]" : "text-[#94A3B8]";

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-10 pb-24 space-y-6 animate-fadeIn">
      <div className="flex items-center gap-3">
        <div
          className={`p-2.5 rounded-xl border ${
            isLight
              ? "bg-[#D1FAE5]/70 border-[#BBE7C9] text-[#39865A]"
              : "bg-[#141C30] border-[#29334D] text-[#60A5FA]"
          }`}
        >
          <History className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Career Analysis History</h1>
          <p className={`text-xs ${mutedText}`}>
            View your past GitHub compatibility dossiers, skill matrices, and rebuilt resumes
          </p>
        </div>
      </div>

      {/* Search Bar */}
      <div className="flex items-center justify-between gap-3 p-4 rounded-xl surface-card">
        <div className="relative w-full md:w-96">
          <Search className={`w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 ${mutedText}`} />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search by GitHub handle, company, or role..."
            className={`w-full rounded-lg pl-9 pr-3.5 py-2 text-xs border focus:outline-none transition-colors ${
              isLight
                ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B] placeholder-[#607568] focus:bg-white focus:border-[#39865A]"
                : "bg-[#0B1020] border-[#29334D] text-[#F8FAFC] placeholder-[#94A3B8] focus:border-[#6366F1]"
            }`}
          />
        </div>
        <span className={`text-xs font-mono ${mutedText}`}>
          {filteredHistory.length} dossier{filteredHistory.length === 1 ? "" : "s"}
        </span>
      </div>

      {/* History Items */}
      {loading ? (
        <div className={`py-16 text-center space-y-2 ${mutedText}`}>
          <Loader2
            className={`w-7 h-7 animate-spin mx-auto ${
              isLight ? "text-[#39865A]" : "text-[#60A5FA]"
            }`}
          />
          <p className="text-sm">Loading career analysis history...</p>
        </div>
      ) : filteredHistory.length === 0 ? (
        <div className="py-16 text-center surface-card space-y-2.5">
          <Clock className={`w-9 h-9 mx-auto ${mutedText}`} />
          <h3 className="text-base font-semibold">No Career Analyses Yet</h3>
          <p className={`text-xs ${mutedText}`}>
            Run an analysis on Rebuild CV to save your GitHub dossier here.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredHistory.map((item) => (
            <button
              type="button"
              key={item.id}
              onClick={() => router.push(`/career/${item.id}`)}
              className="w-full text-left p-5 rounded-xl glass-card flex items-center justify-between gap-4"
            >
              <div className="space-y-1.5 min-w-0">
                <div className="flex items-center gap-2 font-semibold text-sm sm:text-base">
                  <Building2 className={`w-4 h-4 shrink-0 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
                  <span className="truncate">{item.company_name} — {item.job_role}</span>
                </div>
                <div className={`flex flex-wrap items-center gap-4 text-xs font-mono ${mutedText}`}>
                  <span className="inline-flex items-center gap-1">
                    <Github className="w-3.5 h-3.5" />
                    @{item.github_username}
                  </span>
                  {item.verified_skills_count !== null && (
                    <span>Verified Skills: {item.verified_skills_count}</span>
                  )}
                  {item.created_at && (
                    <span>Date: {new Date(item.created_at).toLocaleDateString()}</span>
                  )}
                </div>
              </div>

              <div className="flex items-center gap-3 shrink-0">
                <span
                  className={`px-2.5 py-1 rounded-md text-xs font-semibold ${
                    isLight
                      ? "bg-[#D1FAE5] text-[#183B2B]"
                      : "bg-[#6366F1]/20 text-[#A78BFA]"
                  }`}
                >
                  {Math.round(item.score)}% Match
                </span>
                <ArrowRight className={`w-4 h-4 ${mutedText}`} />
              </div>
            </button>
          ))}
        </div>
      )}
    </div>
  );
}
