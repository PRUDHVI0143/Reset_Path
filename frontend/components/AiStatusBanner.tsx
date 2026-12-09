"use client";

import { useEffect, useState } from "react";
import { Info, CheckCircle2 } from "lucide-react";
import { fetchV2Health } from "@/lib/v2-api";
import { useTheme } from "./ThemeProvider";

export default function AiStatusBanner() {
  const { theme } = useTheme();
  const isLight = theme === "light";
  const [status, setStatus] = useState<"checking" | "online" | "offline">("checking");
  const [capabilities, setCapabilities] = useState<any>(null);

  useEffect(() => {
    fetchV2Health()
      .then((res) => {
        setCapabilities(res.capabilities || {});
        setStatus("online");
      })
      .catch(() => setStatus("offline"));
  }, []);

  if (status === "checking") return null;

  const llmReady = capabilities?.gemini_configured || capabilities?.groq_configured;

  return (
    <div
      className={`rounded-xl border px-4 py-2.5 text-xs flex flex-wrap items-center justify-between gap-2 ${
        isLight
          ? "bg-white border-[#DDEBE1] text-[#183B2B]"
          : "bg-[#141C30] border-[#29334D] text-[#CBD5E1]"
      }`}
    >
      <div className="flex items-center gap-2">
        {status === "online" ? (
          <CheckCircle2 className={`w-4 h-4 shrink-0 ${isLight ? "text-[#39865A]" : "text-[#60A5FA]"}`} />
        ) : (
          <Info className={`w-4 h-4 shrink-0 ${isLight ? "text-[#607568]" : "text-[#94A3B8]"}`} />
        )}
        <span>
          {status === "online"
            ? llmReady
              ? "Reset Path 2.0 Agentic Backend Online · Live LLM & Source-Code Intelligence Active"
              : "Reset Path 2.0 Backend Online · Deterministic Evidence Mode (Configure GEMINI_API_KEY for live LLM)"
            : "FastAPI v2 Backend Offline · Using Legacy Serverless Mode (Start uvicorn backend.main:app for Agentic AI)"}
        </span>
      </div>
      {status === "online" && capabilities && (
        <span className={`text-[11px] font-mono ${isLight ? "text-[#607568]" : "text-[#94A3B8]"}`}>
          DB: {capabilities.database_backend}
        </span>
      )}
    </div>
  );
}
