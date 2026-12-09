"use client";

import { useState } from "react";
import { Compass, Send, Loader2, AlertCircle } from "lucide-react";
import { chatWithCoachV2 } from "@/lib/v2-api";
import { useTheme } from "@/components/ThemeProvider";

interface CoachMessage {
  role: "user" | "coach";
  text: string;
}

export default function CareerCoachPage() {
  const { theme } = useTheme();
  const isLight = theme === "light";
  const mutedText = isLight ? "text-[#607568]" : "text-[#94A3B8]";

  const [message, setMessage] = useState("");
  const [messages, setMessages] = useState<CoachMessage[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleSend = async (e: React.FormEvent) => {
    e.preventDefault();
    const text = message.trim();
    if (!text || loading) return;

    setError(null);
    setMessages((prev) => [...prev, { role: "user", text }]);
    setMessage("");
    setLoading(true);

    try {
      const res = await chatWithCoachV2({ message: text });
      setMessages((prev) => [...prev, { role: "coach", text: res.reply }]);
    } catch (err: any) {
      setError(err.message || "Failed to reach Career Coach API.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 pt-10 pb-24 space-y-6 animate-fadeIn">
      <div className="flex items-center gap-3">
        <div
          className={`p-2.5 rounded-xl border ${
            isLight
              ? "bg-[#D1FAE5]/70 border-[#BBE7C9] text-[#39865A]"
              : "bg-[#141C30] border-[#29334D] text-[#A78BFA]"
          }`}
        >
          <Compass className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-xl font-semibold tracking-tight">Personal AI Career Coach</h1>
          <p className={`text-xs ${mutedText}`}>
            Adaptive study plans, skill prioritization, and interview preparation guidance
          </p>
        </div>
      </div>

      <div className="surface-card p-5 space-y-4 min-h-[360px] flex flex-col justify-between">
        <div className="space-y-3">
          {messages.length === 0 ? (
            <div className={`py-14 text-center text-xs ${mutedText}`}>
              Ask your Career Coach for a weekly study plan, how to close specific skill gaps, or how to prepare within your available hours.
            </div>
          ) : (
            messages.map((m, i) => (
              <div
                key={i}
                className={`p-3.5 rounded-xl border text-xs leading-relaxed ${
                  m.role === "user"
                    ? isLight
                      ? "bg-[#D1FAE5]/45 border-[#BBE7C9]"
                      : "bg-[#6366F1]/15 border-[#6366F1]/40"
                    : isLight
                    ? "bg-[#F4FAF6] border-[#DDEBE1]"
                    : "bg-[#0B1020] border-[#29334D]"
                }`}
              >
                <div className="font-semibold mb-1">{m.role === "user" ? "You" : "Career Coach"}</div>
                <p className="whitespace-pre-wrap">{m.text}</p>
              </div>
            ))
          )}
          {loading && (
            <div className={`flex items-center gap-2 text-xs ${mutedText}`}>
              <Loader2 className="w-4 h-4 animate-spin" />
              <span>Preparing coaching guidance...</span>
            </div>
          )}
        </div>

        {error && (
          <div className="flex items-center gap-2 text-xs text-rose-500">
            <AlertCircle className="w-4 h-4" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSend} className="flex items-center gap-2 pt-3 border-t border-inherit">
          <input
            type="text"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="e.g. I have 8 hours a week—how should I close my Docker & PostgreSQL gaps?"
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
            <span>Send</span>
          </button>
        </form>
      </div>
    </div>
  );
}
