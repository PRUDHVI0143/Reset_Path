"use client";

import { useEffect, useState } from "react";
import { FileCode2, ExternalLink, ShieldCheck, AlertTriangle, Download, Share2, Check } from "lucide-react";
import { exportV2Report, fetchV2History, fetchV2Report, shareV2Report } from "@/lib/v2-api";
import { useTheme } from "@/components/ThemeProvider";

const API_BASE = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/+$/, "");

export default function EvidenceExplorerPage() {
  const { theme } = useTheme();
  const isLight = theme === "light";
  const mutedText = isLight ? "text-[#607568]" : "text-[#94A3B8]";

  const [reports, setReports] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [report, setReport] = useState<any>(null);
  const [filterCat, setFilterCat] = useState<string>("all");
  const [shareUrl, setShareUrl] = useState<string>("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    fetchV2History()
      .then((list) => {
        setReports(list);
        if (list.length > 0) setSelectedId(list[0].id);
      })
      .catch(() => setReports([]));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    fetchV2Report(selectedId).then(setReport).catch(() => setReport(null));
  }, [selectedId]);

  const evidences: any[] = report?.evidences || [];
  const filtered = evidences.filter((ev) => filterCat === "all" || ev.evidence_category === filterCat);

  const handleShare = async () => {
    if (!selectedId) return;
    try {
      const data = await shareV2Report(selectedId);
      const url = `${API_BASE}${data.share_path}`;
      setShareUrl(url);
      navigator.clipboard?.writeText(url).catch(() => {});
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch {
      // Ignore if backend unreachable
    }
  };

  const handleExport = async (format: "pdf" | "docx") => {
    if (!selectedId) return;
    try {
      const blob = await exportV2Report(selectedId, format);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `resetpath_${selectedId.slice(0, 8)}.${format}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch {
      // Ignore if backend unreachable
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 pt-10 pb-24 space-y-6 animate-fadeIn">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div
            className={`p-2.5 rounded-xl border ${
              isLight
                ? "bg-[#D1FAE5]/70 border-[#BBE7C9] text-[#39865A]"
                : "bg-[#141C30] border-[#29334D] text-[#60A5FA]"
            }`}
          >
            <FileCode2 className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-tight">Evidence Explorer</h1>
            <p className={`text-xs ${mutedText}`}>
              Inspect verified source-code citations, line numbers, and commit references
            </p>
          </div>
        </div>

        {reports.length > 0 && (
          <div className="flex flex-wrap items-center gap-2">
            <select
              value={selectedId}
              onChange={(e) => setSelectedId(e.target.value)}
              className={`rounded-lg px-3 py-2 text-xs border focus:outline-none ${
                isLight
                  ? "bg-white border-[#DDEBE1] text-[#183B2B]"
                  : "bg-[#141C30] border-[#29334D] text-[#F8FAFC]"
              }`}
            >
              {reports.map((r) => (
                <option key={r.id} value={r.id}>
                  @{r.github_username} · {r.company_name} ({r.alignment_score}%)
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => handleExport("pdf")}
              className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border ${
                isLight
                  ? "bg-white border-[#DDEBE1] text-[#183B2B] hover:bg-[#F4FAF6]"
                  : "bg-[#141C30] border-[#29334D] text-[#F8FAFC] hover:bg-[#1A243D]"
              }`}
            >
              <Download className="w-3.5 h-3.5" />
              <span>PDF</span>
            </button>

            <button
              type="button"
              onClick={() => handleExport("docx")}
              className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-medium border ${
                isLight
                  ? "bg-white border-[#DDEBE1] text-[#183B2B] hover:bg-[#F4FAF6]"
                  : "bg-[#141C30] border-[#29334D] text-[#F8FAFC] hover:bg-[#1A243D]"
              }`}
            >
              <Download className="w-3.5 h-3.5" />
              <span>DOCX</span>
            </button>

            <button
              type="button"
              onClick={handleShare}
              className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold ${
                isLight
                  ? "bg-[#39865A] hover:bg-[#2F714B] text-white"
                  : "bg-[#6366F1] hover:bg-[#5558E6] text-white"
              }`}
            >
              {copied ? <Check className="w-3.5 h-3.5" /> : <Share2 className="w-3.5 h-3.5" />}
              <span>{copied ? "Link Copied" : "Share"}</span>
            </button>
          </div>
        )}
      </div>

      {shareUrl && (
        <div className="surface-card p-3 text-xs font-mono break-all">
          Shared Report URL: {shareUrl}
        </div>
      )}

      {/* Filter Pills */}
      <div className="flex flex-wrap gap-2">
        {["all", "implemented", "dependency_only", "test", "config"].map((cat) => (
          <button
            key={cat}
            type="button"
            onClick={() => setFilterCat(cat)}
            className={`px-3 py-1.5 rounded-lg text-xs font-medium border capitalize transition-colors ${
              filterCat === cat
                ? isLight
                  ? "bg-[#39865A] border-[#39865A] text-white"
                  : "bg-[#6366F1] border-[#6366F1] text-white"
                : isLight
                ? "bg-white border-[#DDEBE1] text-[#607568]"
                : "bg-[#141C30] border-[#29334D] text-[#94A3B8]"
            }`}
          >
            {cat.replace("_", " ")}
          </button>
        ))}
      </div>

      {/* Evidence List */}
      {filtered.length === 0 ? (
        <div className="surface-card py-14 text-center space-y-2">
          <AlertTriangle className={`w-8 h-8 mx-auto ${mutedText}`} />
          <div className="text-sm font-semibold">No Evidence Records Found</div>
          <p className={`text-xs ${mutedText}`}>
            Run a v2 career analysis to inspect source-code citations and line-level evidence.
          </p>
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((ev, idx) => (
            <div key={idx} className="surface-card p-4 space-y-2.5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <ShieldCheck className={`w-4 h-4 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
                  <span className="text-sm font-semibold">{ev.skill_name}</span>
                  <span
                    className={`text-[10px] font-medium px-2 py-0.5 rounded-md ${
                      isLight
                        ? "bg-[#D1FAE5] text-[#183B2B]"
                        : "bg-[#6366F1]/20 text-[#A78BFA]"
                    }`}
                  >
                    {ev.evidence_category}
                  </span>
                </div>

                {ev.source_url && (
                  <a
                    href={ev.source_url}
                    target="_blank"
                    rel="noreferrer"
                    className={`inline-flex items-center gap-1 text-xs font-mono hover:underline ${
                      isLight ? "text-[#39865A]" : "text-[#60A5FA]"
                    }`}
                  >
                    <span>
                      {ev.repo_name}/{ev.file_path}#L{ev.start_line}-L{ev.end_line}
                    </span>
                    <ExternalLink className="w-3 h-3" />
                  </a>
                )}
              </div>

              <p className={`text-xs ${mutedText}`}>{ev.explanation}</p>

              <pre
                className={`p-3 rounded-lg text-[11px] font-mono overflow-x-auto border ${
                  isLight
                    ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B]"
                    : "bg-[#0B1020] border-[#29334D] text-[#CBD5E1]"
                }`}
              >
                {ev.excerpt}
              </pre>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
