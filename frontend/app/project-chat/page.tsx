"use client";

import { useState } from "react";
import { MessageSquareCode, Send, FileCode2, Loader2, AlertCircle } from "lucide-react";
import { chatWithProjectV2 } from "@/lib/v2-api";
import { useTheme } from "@/components/ThemeProvider";

interface Citation {
  repo_name: string;
  file_path: string;
  symbol_name: string;
  start_line: number;
  end_line: number;
  hybrid_score: number;
}

interface ChatMessage {
  role: "user" | "assistant";
  text: string;
  citations?: Citation[];
  mode?: string;
}

const SUGGESTED_PROMPTS = [
  "Explain my project architecture.",
  "How does my backend work?",
  "Which design patterns and skills does my code demonstrate?",
  "Suggest improvements to my implementation.",
];

export default function ProjectChatPage() {
  const { theme } = useTheme();
  const isLight = theme === "light";

  const [question, setQuestion] = useState("");
  const [repoName, setRepoName] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const mutedText = isLight ? "text-[#607568]" : "text-[#94A3B8]";

  const handleAsk = async (qText?: string) => {
    const query = (qText ?? question).trim();
    if (!query || loading) return;

    setError(null);
    setMessages((prev) => [...prev, { role: "user", text: query }]);
    if (!qText) setQuestion("");
    setLoading(true);

    try {
      const res = await chatWithProjectV2({
        question: query,
        repo_name: repoName.trim() || undefined,
      });
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.answer,
          citations: res.citations || [],
          mode: res.mode,
        },
      ]);
    } catch (err: any) {
      setError(err.message || "Could not reach backend RAG service.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 pt-10 pb-24 space-y-6 animate-fadeIn">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-3">
          <div
            className={`p-2.5 rounded-xl border ${
              isLight
                ? "bg-[#D1FAE5]/70 border-[#BBE7C9] text-[#39865A]"
                : "bg-[#141C30] border-[#29334D] text-[#60A5FA]"
            }`}
          >
            <MessageSquareCode className="w-5 h-5" />
          </div>
          <div>
            <h1 className="text-xl font-semibold tracking-tight">Chat with My Project</h1>
            <p className={`text-xs ${mutedText}`}>
              Evidence-backed RAG Q&amp;A over your indexed GitHub repositories
            </p>
          </div>
        </div>

        <input
          type="text"
          value={repoName}
          onChange={(e) => setRepoName(e.target.value)}
          placeholder="Filter by repo name (optional)"
          className={`rounded-lg px-3 py-2 text-xs border focus:outline-none ${
            isLight
              ? "bg-white border-[#DDEBE1] text-[#183B2B] placeholder-[#607568]"
              : "bg-[#141C30] border-[#29334D] text-[#F8FAFC] placeholder-[#94A3B8]"
          }`}
        />
      </div>

      {/* Suggested Prompts */}
      <div className="flex flex-wrap gap-2">
        {SUGGESTED_PROMPTS.map((p) => (
          <button
            key={p}
            type="button"
            onClick={() => handleAsk(p)}
            className={`text-xs px-3 py-1.5 rounded-lg border transition-colors ${
              isLight
                ? "bg-white border-[#DDEBE1] text-[#183B2B] hover:border-[#39865A]"
                : "bg-[#141C30] border-[#29334D] text-[#CBD5E1] hover:border-[#6366F1]"
            }`}
          >
            {p}
          </button>
        ))}
      </div>

      {/* Chat Thread */}
      <div className="surface-card p-5 space-y-4 min-h-[340px] flex flex-col justify-between">
        <div className="space-y-4">
          {messages.length === 0 ? (
            <div className={`py-14 text-center text-xs ${mutedText}`}>
              Ask a question about your architecture, algorithms, or interview talking points.
              Run a Career Analysis first to index your repositories.
            </div>
          ) : (
            messages.map((msg, idx) => (
              <div
                key={idx}
                className={`p-4 rounded-xl border text-xs space-y-2.5 ${
                  msg.role === "user"
                    ? isLight
                      ? "bg-[#D1FAE5]/45 border-[#BBE7C9]"
                      : "bg-[#6366F1]/15 border-[#6366F1]/40"
                    : isLight
                    ? "bg-[#F4FAF6] border-[#DDEBE1]"
                    : "bg-[#0B1020] border-[#29334D]"
                }`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-semibold">
                    {msg.role === "user" ? "You" : "Project Intelligence"}
                  </span>
                  {msg.mode && <span className={`text-[10px] ${mutedText}`}>{msg.mode}</span>}
                </div>
                <p className="whitespace-pre-wrap leading-relaxed">{msg.text}</p>

                {msg.citations && msg.citations.length > 0 && (
                  <div className="pt-2 space-y-1.5">
                    <div className={`text-[11px] font-semibold ${mutedText}`}>
                      Source References:
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {msg.citations.map((c, cIdx) => (
                        <span
                          key={cIdx}
                          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md border text-[11px] font-mono ${
                            isLight
                              ? "bg-white border-[#DDEBE1] text-[#183B2B]"
                              : "bg-[#141C30] border-[#29334D] text-[#60A5FA]"
                          }`}
                        >
                          <FileCode2 className="w-3 h-3" />
                          <span>
                            {c.repo_name}/{c.file_path}#L{c.start_line}-L{c.end_line}
                          </span>
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            ))
          )}
          {loading && (
            <div className={`flex items-center gap-2 text-xs ${mutedText}`}>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Retrieving source-code chunks...</span>
            </div>
          )}
        </div>

        {error && (
          <div className="flex items-center gap-2 text-xs text-rose-500">
            <AlertCircle className="w-4 h-4" />
            <span>{error}</span>
          </div>
        )}

        <form
          onSubmit={(e) => {
            e.preventDefault();
            handleAsk();
          }}
          className="flex items-center gap-2 pt-3 border-t border-inherit"
        >
          <input
            type="text"
            value={question}
            onChange={(e) => setQuestion(e.target.value)}
            placeholder="Ask about your repository architecture, API routes, or weaknesses..."
            className={`flex-1 rounded-lg px-3.5 py-2.5 text-xs border focus:outline-none ${
              isLight
                ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B] placeholder-[#607568] focus:bg-white focus:border-[#39865A]"
                : "bg-[#0B1020] border-[#29334D] text-[#F8FAFC] placeholder-[#94A3B8] focus:border-[#6366F1]"
            }`}
          />
          <button
            type="submit"
            disabled={loading}
            className={`px-4 py-2.5 rounded-lg text-xs font-semibold inline-flex items-center gap-1.5 transition-colors ${
              isLight
                ? "bg-[#39865A] hover:bg-[#2F714B] text-white"
                : "bg-[#6366F1] hover:bg-[#5558E6] text-white"
            }`}
          >
            <Send className="w-3.5 h-3.5" />
            <span>Ask</span>
          </button>
        </form>
      </div>
    </div>
  );
}
