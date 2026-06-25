import type { Metadata, Viewport } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import Navbar from "@/components/layout/Navbar";
import { Toaster } from "@/components/ui/sonner";
import { ThemeProvider } from "@/components/theme-provider";

const inter = Inter({ subsets: ["latin"], variable: "--font-inter" });

export const metadata: Metadata = {
  title: {
    default: "DocuMind AI — Intelligent Document Analysis",
    template: "%s | DocuMind AI",
  },
  description:
    "Upload documents and ask AI-powered questions with semantic search, powered by Gemini 2.5 Flash and ChromaDB vector database.",
  keywords: ["document AI", "RAG", "semantic search", "Gemini", "ChromaDB", "document Q&A"],
  authors: [{ name: "DocuMind AI Team" }],
  robots: { index: true, follow: true },
  openGraph: {
    type: "website",
    title: "DocuMind AI",
    description: "AI-powered document intelligence platform",
    siteName: "DocuMind AI",
  },
};

export const viewport: Viewport = {
  themeColor: "#020206",
  colorScheme: "dark light",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className={inter.variable} suppressHydrationWarning>
      <body className="noise bg-grid min-h-screen bg-background text-foreground antialiased transition-colors duration-300">
        <ThemeProvider
          attribute="class"
          defaultTheme="dark"
          enableSystem
          disableTransitionOnChange
        >
          {/* Ambient background blobs */}
          <div className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
            <div className="absolute -top-40 -right-40 h-80 w-80 rounded-full bg-indigo-600/10 dark:bg-indigo-600/5 blur-[120px]" />
            <div className="absolute top-1/3 -left-40 h-80 w-80 rounded-full bg-purple-600/8 dark:bg-purple-600/4 blur-[120px]" />
            <div className="absolute bottom-0 right-1/4 h-60 w-60 rounded-full bg-cyan-600/6 dark:bg-cyan-600/3 blur-[100px]" />
          </div>

          <Navbar />
          <main className="pt-16">
            {children}
          </main>
          <Toaster position="bottom-right" theme="dark" richColors />
        </ThemeProvider>
      </body>
    </html>
  );
}
