"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import Image from "next/image";
import { usePathname, useRouter } from "next/navigation";
import { Sparkles, History, Sun, Moon, LayoutDashboard, MessageSquareCode, Compass, FileCode2, LogIn, LogOut } from "lucide-react";
import { useTheme } from "./ThemeProvider";
import { createClient } from "@/utils/supabase/client";

export default function Navbar() {
  const { theme, toggleTheme } = useTheme();
  const pathname = usePathname();
  const router = useRouter();
  const isLight = theme === "light";
  const [userEmail, setUserEmail] = useState<string | null>(null);

  useEffect(() => {
    const supabase = createClient();
    supabase.auth.getUser().then(({ data }) => {
      setUserEmail(data.user?.email ?? null);
    });
    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      setUserEmail(session?.user?.email ?? null);
    });
    return () => sub.subscription.unsubscribe();
  }, []);

  const handleSignOut = async () => {
    const supabase = createClient();
    await supabase.auth.signOut();
    setUserEmail(null);
    router.refresh();
  };

  const isDashboardActive = pathname === "/dashboard";
  const isRebuildActive = pathname === "/" || pathname.startsWith("/career");
  const isEvidenceActive = pathname.startsWith("/evidence");
  const isProjectChatActive = pathname.startsWith("/project-chat");
  const isCoachActive = pathname.startsWith("/coach");
  const isHistoryActive = pathname.startsWith("/history");

  return (
    <header className="sticky top-0 z-50">
      <nav className="themed-nav px-4 sm:px-6 h-16 flex items-center justify-between max-w-full">
        <div className="max-w-6xl w-full mx-auto flex items-center justify-between gap-4">
          {/* Brand */}
          <Link href="/" className="flex items-center gap-3 group shrink-0">
            <div
              className={`w-9 h-9 rounded-lg overflow-hidden flex items-center justify-center border transition-colors duration-200 ${
                isLight
                  ? "border-[#DDEBE1] bg-white"
                  : "border-[#29334D] bg-[#141C30]"
              }`}
            >
              <Image
                src="/logo.png"
                alt="Reset Path Logo"
                width={36}
                height={36}
                priority
                className="w-full h-full object-cover"
              />
            </div>
            <div className="leading-tight">
              <span
                className={`text-base sm:text-lg font-semibold tracking-tight block ${
                  isLight ? "text-[#183B2B]" : "text-[#F8FAFC]"
                }`}
              >
                Reset Path
              </span>
              <span
                className={`hidden sm:block text-[11px] font-medium ${
                  isLight ? "text-[#607568]" : "text-[#94A3B8]"
                }`}
              >
                GitHub Career &amp; Interview AI
              </span>
            </div>
          </Link>

          {/* Navigation + Theme Toggle */}
          <div className="flex items-center gap-1.5 sm:gap-2 overflow-x-auto">
            {[
              { href: "/dashboard", label: "Dashboard", active: isDashboardActive, icon: <LayoutDashboard className="w-3.5 h-3.5" /> },
              { href: "/", label: "Rebuild CV", active: isRebuildActive, icon: <Sparkles className="w-3.5 h-3.5" /> },
              { href: "/evidence", label: "Evidence", active: isEvidenceActive, icon: <FileCode2 className="w-3.5 h-3.5" /> },
              { href: "/project-chat", label: "Project Chat", active: isProjectChatActive, icon: <MessageSquareCode className="w-3.5 h-3.5" /> },
              { href: "/coach", label: "Coach", active: isCoachActive, icon: <Compass className="w-3.5 h-3.5" /> },
              { href: "/history", label: "History", active: isHistoryActive, icon: <History className="w-3.5 h-3.5" /> },
            ].map((nav) => (
              <Link
                key={nav.href}
                href={nav.href}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs sm:text-sm font-medium border transition-all duration-200 shrink-0 ${
                  nav.active
                    ? isLight
                      ? "bg-[#D1FAE5] border-[#BBE7C9] text-[#183B2B] font-semibold"
                      : "bg-[#6366F1]/15 border-[#6366F1]/40 text-[#F8FAFC] font-semibold"
                    : isLight
                    ? "border-transparent text-[#607568] hover:bg-[#ECF7F0] hover:text-[#183B2B]"
                    : "border-transparent text-[#94A3B8] hover:bg-[#141C30] hover:text-[#F8FAFC]"
                }`}
              >
                <span className={nav.active ? (isLight ? "text-[#39865A]" : "text-[#60A5FA]") : "opacity-75"}>
                  {nav.icon}
                </span>
                <span className="hidden md:inline">{nav.label}</span>
              </Link>
            ))}

            <div
              className={`h-5 w-px mx-0.5 ${
                isLight ? "bg-[#DDEBE1]" : "bg-[#29334D]"
              }`}
            />

            <button
              type="button"
              onClick={toggleTheme}
              className="theme-toggle"
              aria-label={isLight ? "Switch to Dark Mode" : "Switch to Light Mode"}
              title={isLight ? "Switch to Dark Mode" : "Switch to Light Mode"}
            >
              {isLight ? (
                <>
                  <Moon className="w-4 h-4 text-[#39865A]" />
                  <span className="hidden sm:inline">Dark</span>
                </>
              ) : (
                <>
                  <Sun className="w-4 h-4 text-[#60A5FA]" />
                  <span className="hidden sm:inline">Light</span>
                </>
              )}
            </button>

            {userEmail ? (
              <button
                type="button"
                onClick={handleSignOut}
                title={`Signed in as ${userEmail} — Click to sign out`}
                className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                  isLight
                    ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B] hover:bg-[#D1FAE5]"
                    : "bg-[#141C30] border-[#29334D] text-[#CBD5E1] hover:border-[#6366F1]"
                }`}
              >
                <LogOut className="w-3.5 h-3.5" />
                <span className="hidden lg:inline">Sign Out</span>
              </button>
            ) : (
              <Link
                href="/auth/login"
                className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-colors ${
                  isLight
                    ? "bg-[#F4FAF6] border-[#DDEBE1] text-[#183B2B] hover:bg-[#D1FAE5]"
                    : "bg-[#141C30] border-[#29334D] text-[#CBD5E1] hover:border-[#6366F1]"
                }`}
              >
                <LogIn className="w-3.5 h-3.5" />
                <span className="hidden sm:inline">Sign In</span>
              </Link>
            )}
          </div>
        </div>
      </nav>
    </header>
  );
}
