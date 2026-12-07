import "./globals.css";
import Navbar from "@/components/Navbar";
import { ThemeProvider } from "@/components/ThemeProvider";
import QuickGuideModal from "@/components/QuickGuideModal";

export const metadata = {
  title: "Reset Path — GitHub CV Rebuilder & Interview AI",
  description:
    "Rebuild your CV for any company using your real GitHub projects. Get tailored project suggestions, tech stack match scores, and interview preparation powered by Reset Path AI.",
  icons: {
    icon: [
      { url: "/favicon.ico", sizes: "any" },
      { url: "/icon.png", type: "image/png", sizes: "512x512" },
    ],
    apple: [{ url: "/apple-touch-icon.png", sizes: "180x180" }],
  },
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="font-sans antialiased relative min-h-screen">
        <ThemeProvider>
          <Navbar />
          <main className="min-h-[calc(100vh-64px)]">{children}</main>
          <QuickGuideModal />
        </ThemeProvider>
      </body>
    </html>
  );
}
