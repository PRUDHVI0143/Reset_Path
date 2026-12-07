"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { History, Search, ArrowRight, Clock, Loader2, Filter } from "lucide-react";
import { fetchResearchHistory } from "@/lib/api";
import { useTheme } from "@/components/ThemeProvider";

export default function HistoryPage() {
  const router = useRouter();
  const { theme } = useTheme();
  const isLight = theme === "light";

  const [history, setHistory] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<string>("all");
  const [searchQuery, setSearchQuery] = useState<string>("");

  useEffect(() => {
    fetchResearchHistory()
      .then((data) => setHistory(data))
      .catch((e) => console.error("Error loading history", e))
      .finally(() => setLoading(false));
  }, []);

  const filteredHistory = history.filter((item) => {
    const matchesFilter = filter === "all" || item.status === filter;
    const matchesQuery = item.question.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesFilter && matchesQuery;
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
          <h1 className="text-xl font-semibold tracking-tight">Research History</h1>
          <p className={`text-xs ${mutedText}`}>View and export past research projects</p>
        </div>
      </div>

      {/* Filters and Search Bar */}
      <div className="flex flex-col md:flex-row items-center justify-between gap-3 p-4 rounded-xl surface-card">
        <div className="relative w-full md:w-80">
          <Search className={`w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 ${mutedText}`} />
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="Search past questions..."
            className={`w-full rounded-lg pl-9 pr-3.5 py-2 text-xs border focus:outline-none transition-colors ${
              isLight
                ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B] placeholder-[#607568] focus:bg-white focus:border-[#39865A]"
                : "bg-[#0B1020] border-[#29334D] text-[#F8FAFC] placeholder-[#94A3B8] focus:border-[#6366F1]"
            }`}
          />
        </div>

        <div className="flex items-center gap-1.5 text-xs flex-wrap">
          <Filter className={`w-3.5 h-3.5 mr-1 ${mutedText}`} />
          {["all", "completed", "running", "failed"].map((st) => {
            const active = filter === st;
            return (
              <button
                key={st}
                type="button"
                onClick={() => setFilter(st)}
                className={`px-3 py-1.5 rounded-lg capitalize font-medium border transition-colors ${
                  active
                    ? isLight
                      ? "bg-[#39865A] border-[#39865A] text-white"
                      : "bg-[#6366F1] border-[#6366F1] text-white"
                    : isLight
                    ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#607568] hover:text-[#183B2B]"
                    : "bg-[#0B1020] border-[#29334D] text-[#94A3B8] hover:text-[#F8FAFC]"
                }`}
              >
                {st}
              </button>
            );
          })}
        </div>
      </div>

      {/* History Items */}
      {loading ? (
        <div className={`py-16 text-center space-y-2 ${mutedText}`}>
          <Loader2
            className={`w-7 h-7 animate-spin mx-auto ${
              isLight ? "text-[#39865A]" : "text-[#60A5FA]"
            }`}
          />
          <p className="text-sm">Loading research history...</p>
        </div>
      ) : filteredHistory.length === 0 ? (
        <div className="py-16 text-center surface-card space-y-2.5">
          <Clock className={`w-9 h-9 mx-auto ${mutedText}`} />
          <h3 className="text-base font-semibold">No Research Found</h3>
          <p className={`text-xs ${mutedText}`}>Try starting a new research prompt on the home page.</p>
        </div>
      ) : (
        <div className="space-y-3">
          {filteredHistory.map((item) => (
            <button
              type="button"
              key={item.id}
              onClick={() =>
                router.push(item.status === "completed" ? `/report/${item.id}` : `/dashboard/${item.id}`)
              }
              className="w-full text-left p-5 rounded-xl glass-card flex items-center justify-between gap-4"
            >
              <div className="space-y-1.5 max-w-2xl">
                <h3 className="font-semibold text-sm sm:text-base">{item.question}</h3>
                <div className={`flex flex-wrap items-center gap-4 text-xs font-mono ${mutedText}`}>
                  <span>Sources: {item.sources_count}</span>
                  <span>
                    Claims: {item.claims_count} (Verified: {item.verified_claims_count})
                  </span>
                  <span>Conflicts: {item.conflicts_count}</span>
                  <span>Created: {new Date(item.created_at).toLocaleDateString()}</span>
                </div>
              </div>

              <div className="flex items-center gap-3 shrink-0">
                <span
                  className={`px-2.5 py-1 rounded-md text-xs font-medium ${
                    item.status === "completed"
                      ? isLight
                        ? "bg-[#D1FAE5] text-[#183B2B]"
                        : "bg-[#6366F1]/20 text-[#A78BFA]"
                      : isLight
                      ? "bg-amber-100 text-amber-800"
                      : "bg-amber-500/20 text-amber-300"
                  }`}
                >
                  {item.status}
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
