"use client";

import Link from "next/link";
import Image from "next/image";
import { usePathname } from "next/navigation";
import { Sparkles, History, Sun, Moon } from "lucide-react";
import { useTheme } from "./ThemeProvider";

export default function Navbar() {
  const { theme, toggleTheme } = useTheme();
  const pathname = usePathname();
  const isLight = theme === "light";

  const isRebuildActive = pathname === "/" || pathname.startsWith("/career");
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
          <div className="flex items-center gap-2 sm:gap-3">
            <Link
              href="/"
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium border transition-all duration-200 ${
                isRebuildActive
                  ? isLight
                    ? "bg-[#D1FAE5] border-[#BBE7C9] text-[#183B2B] font-semibold"
                    : "bg-[#6366F1]/15 border-[#6366F1]/40 text-[#F8FAFC] font-semibold"
                  : isLight
                  ? "border-transparent text-[#607568] hover:bg-[#ECF7F0] hover:text-[#183B2B]"
                  : "border-transparent text-[#94A3B8] hover:bg-[#141C30] hover:text-[#F8FAFC]"
              }`}
            >
              <Sparkles
                className={`w-4 h-4 ${
                  isRebuildActive
                    ? isLight
                      ? "text-[#39865A]"
                      : "text-[#A78BFA]"
                    : "opacity-75"
                }`}
              />
              <span>Rebuild CV</span>
            </Link>

            <Link
              href="/history"
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm font-medium border transition-all duration-200 ${
                isHistoryActive
                  ? isLight
                    ? "bg-[#D1FAE5] border-[#BBE7C9] text-[#183B2B] font-semibold"
                    : "bg-[#6366F1]/15 border-[#6366F1]/40 text-[#F8FAFC] font-semibold"
                  : isLight
                  ? "border-transparent text-[#607568] hover:bg-[#ECF7F0] hover:text-[#183B2B]"
                  : "border-transparent text-[#94A3B8] hover:bg-[#141C30] hover:text-[#F8FAFC]"
              }`}
            >
              <History
                className={`w-4 h-4 ${
                  isHistoryActive
                    ? isLight
                      ? "text-[#39865A]"
                      : "text-[#60A5FA]"
                    : "opacity-75"
                }`}
              />
              <span className="hidden xs:inline sm:inline">History</span>
            </Link>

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
          </div>
        </div>
      </nav>
    </header>
  );
}
