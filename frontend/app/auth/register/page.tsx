"use client";

import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Lock, Mail, ArrowRight, Loader2, AlertCircle, CheckCircle2 } from "lucide-react";
import { createClient } from "@/utils/supabase/client";
import { useTheme } from "@/components/ThemeProvider";

export default function RegisterPage() {
  const { theme } = useTheme();
  const isLight = theme === "light";
  const mutedText = isLight ? "text-[#607568]" : "text-[#94A3B8]";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const router = useRouter();

  const handleRegister = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSuccess(null);
    setLoading(true);

    try {
      const supabase = createClient();
      const { data, error: signUpErr } = await supabase.auth.signUp({
        email: email.trim(),
        password,
      });

      if (signUpErr) {
        setError(signUpErr.message);
        setLoading(false);
        return;
      }

      if (data.session) {
        router.push("/dashboard");
        router.refresh();
      } else {
        setSuccess("Account created! Please check your email to confirm your address before signing in.");
        setLoading(false);
      }
    } catch (err: any) {
      setError(err.message || "Registration failed.");
      setLoading(false);
    }
  };

  return (
    <div className="max-w-md mx-auto px-4 sm:px-6 py-16 animate-fadeIn">
      <div className="p-7 rounded-xl surface-card space-y-6">
        <div className="text-center space-y-1.5">
          <h1 className="text-xl font-semibold tracking-tight">Create Reset Path Account</h1>
          <p className={`text-xs ${mutedText}`}>
            Save your GitHub analyses, resumes, and interview sessions securely
          </p>
        </div>

        {error && (
          <div className="flex items-start gap-2 p-3 rounded-lg border border-rose-500/30 bg-rose-500/10 text-rose-500 text-xs">
            <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{error}</span>
          </div>
        )}

        {success && (
          <div
            className={`flex items-start gap-2 p-3 rounded-lg border text-xs ${
              isLight
                ? "bg-[#D1FAE5] border-[#BBE7C9] text-[#183B2B]"
                : "bg-[#6366F1]/15 border-[#6366F1]/40 text-[#CBD5E1]"
            }`}
          >
            <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{success}</span>
          </div>
        )}

        <form onSubmit={handleRegister} className="space-y-4">
          <div className="space-y-1.5">
            <label className="text-xs font-semibold">Email Address</label>
            <div className="relative">
              <Mail className={`w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 ${mutedText}`} />
              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com"
                required
                className={`w-full rounded-lg pl-9 pr-3.5 py-2.5 text-xs border focus:outline-none ${
                  isLight
                    ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B] focus:bg-white focus:border-[#39865A]"
                    : "bg-[#0B1020] border-[#29334D] text-[#F8FAFC] focus:border-[#6366F1]"
                }`}
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <label className="text-xs font-semibold">Password (min 6 chars)</label>
            <div className="relative">
              <Lock className={`w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 ${mutedText}`} />
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                minLength={6}
                required
                className={`w-full rounded-lg pl-9 pr-3.5 py-2.5 text-xs border focus:outline-none ${
                  isLight
                    ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B] focus:bg-white focus:border-[#39865A]"
                    : "bg-[#0B1020] border-[#29334D] text-[#F8FAFC] focus:border-[#6366F1]"
                }`}
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={loading}
            className={`w-full py-2.5 rounded-lg font-semibold text-sm flex items-center justify-center gap-2 transition-colors ${
              isLight
                ? "bg-[#39865A] hover:bg-[#2F714B] text-white"
                : "bg-[#6366F1] hover:bg-[#5558E6] text-white"
            }`}
          >
            {loading ? <Loader2 className="w-4 h-4 animate-spin" /> : <span>Create Account</span>}
            {!loading && <ArrowRight className="w-4 h-4" />}
          </button>
        </form>

        <p className={`text-center text-xs ${mutedText}`}>
          Already have an account?{" "}
          <Link
            href="/auth/login"
            className={`font-semibold hover:underline ${
              isLight ? "text-[#39865A]" : "text-[#60A5FA]"
            }`}
          >
            Sign In
          </Link>
        </p>
      </div>
    </div>
  );
}
