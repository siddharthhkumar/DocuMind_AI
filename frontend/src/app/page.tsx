"use client";

import { motion, Variants } from "framer-motion";
import Link from "next/link";
import { FileText, MessageSquare, Zap, Database, Shield, ArrowRight, Sparkles } from "lucide-react";

const containerVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { staggerChildren: 0.1 },
  },
};

const itemVariants: Variants = {
  hidden: { y: 20, opacity: 0 },
  visible: {
    y: 0,
    opacity: 1,
    transition: { type: "spring", stiffness: 100, damping: 15 },
  },
};

const features = [
  {
    icon: Zap,
    title: "Gemini 2.5 Flash",
    description: "State-of-the-art AI reasoning with real-time streaming responses and cited sources.",
    color: "from-indigo-500/5 to-purple-500/5 dark:from-indigo-500/10 dark:to-purple-500/10",
    border: "border-indigo-500/10 dark:border-indigo-500/20",
    iconColor: "text-indigo-600 dark:text-indigo-400",
  },
  {
    icon: Database,
    title: "ChromaDB Vector Search",
    description: "Semantic similarity search over your documents with HuggingFace embeddings.",
    color: "from-purple-500/5 to-pink-500/5 dark:from-purple-500/10 dark:to-pink-500/10",
    border: "border-purple-500/10 dark:border-purple-500/20",
    iconColor: "text-purple-600 dark:text-purple-400",
  },
  {
    icon: FileText,
    title: "Multi-format Support",
    description: "Upload PDF, DOCX, and TXT files. Documents are chunked and indexed automatically.",
    color: "from-cyan-500/5 to-blue-500/5 dark:from-cyan-500/10 dark:to-blue-500/10",
    border: "border-cyan-500/10 dark:border-cyan-500/20",
    iconColor: "text-cyan-600 dark:text-cyan-400",
  },
  {
    icon: Zap,
    title: "Real-time Streaming",
    description: "Watch answers stream in token by token, with sources shown as they're retrieved.",
    color: "from-amber-500/5 to-orange-500/5 dark:from-amber-500/10 dark:to-orange-500/10",
    border: "border-amber-500/10 dark:border-amber-500/20",
    iconColor: "text-amber-600 dark:text-amber-400",
  },
  {
    icon: Shield,
    title: "Source Citations",
    description: "Every answer comes with precise citations showing exactly which document and chunk was used.",
    color: "from-emerald-500/5 to-teal-500/5 dark:from-emerald-500/10 dark:to-teal-500/10",
    border: "border-emerald-500/10 dark:border-emerald-500/20",
    iconColor: "text-emerald-600 dark:text-emerald-400",
  },
  {
    icon: MessageSquare,
    title: "Chat Interface",
    description: "Conversational Q&A interface with chat history and the ability to focus on specific documents.",
    color: "from-rose-500/5 to-pink-500/5 dark:from-rose-500/10 dark:to-pink-500/10",
    border: "border-rose-500/10 dark:border-rose-500/20",
    iconColor: "text-rose-600 dark:text-rose-400",
  },
];

export default function HomePage() {
  return (
    <div className="relative">
      {/* ── Hero Section ──────────────────────────────────────── */}
      <section className="relative min-h-[calc(100vh-4rem)] flex items-center justify-center overflow-hidden">
        {/* Glow ambient effects */}
        <div className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
          <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 h-[500px] w-[500px] rounded-full bg-indigo-500/10 dark:bg-indigo-500/5 blur-[120px]" />
          <div className="absolute top-1/3 left-1/3 -translate-y-1/2 h-[400px] w-[400px] rounded-full bg-purple-500/10 dark:bg-purple-500/5 blur-[100px]" />
        </div>

        {/* Hero content */}
        <motion.div
          className="relative z-10 mx-auto max-w-4xl px-6 text-center"
          initial="hidden"
          animate="visible"
          variants={containerVariants}
        >
          {/* Badge */}
          <motion.div
            className="mb-8 inline-flex items-center gap-2 rounded-full border border-indigo-500/30 bg-indigo-500/10 px-4 py-2 text-sm font-medium text-indigo-600 dark:text-indigo-300 backdrop-blur-sm"
            variants={itemVariants}
          >
            <Sparkles className="h-3.5 w-3.5 text-indigo-500" />
            Powered by Gemini 2.5 Flash + ChromaDB
          </motion.div>

          {/* Heading */}
          <motion.h1
            className="text-5xl sm:text-6xl lg:text-7xl font-black tracking-tight leading-[1.05]"
            variants={itemVariants}
          >
            <span className="text-foreground">Your Documents.</span>
            <br />
            <span className="gradient-text">Intelligently Answered.</span>
          </motion.h1>

          {/* Subheading */}
          <motion.p
            className="mt-6 text-base sm:text-lg text-muted-foreground max-w-2xl mx-auto leading-relaxed"
            variants={itemVariants}
          >
            Upload any document and instantly query it with natural language.
            DocuMind AI uses semantic search and Gemini to give you precise,
            cited answers in real time.
          </motion.p>

          {/* CTAs */}
          <motion.div
            className="mt-10 flex flex-col sm:flex-row items-center justify-center gap-4"
            variants={itemVariants}
          >
            <Link
              href="/documents"
              className="group flex items-center gap-2 rounded-2xl bg-primary text-primary-foreground px-8 py-4 text-sm font-semibold shadow-sm hover:bg-primary/95 transition-all hover:-translate-y-0.5"
            >
              Upload Documents
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" />
            </Link>
            <Link
              href="/query"
              className="flex items-center gap-2 rounded-2xl border border-border bg-card px-8 py-4 text-sm font-semibold text-foreground backdrop-blur-sm transition-all hover:bg-accent"
            >
              <MessageSquare className="h-4 w-4 text-muted-foreground" />
              Ask AI Now
            </Link>
          </motion.div>

          {/* Stats */}
          <motion.div
            className="mt-16 grid grid-cols-3 gap-6 sm:gap-12 max-w-lg mx-auto"
            variants={itemVariants}
          >
            {[
              { value: "PDF · DOCX · TXT", label: "Supported formats" },
              { value: "50MB", label: "Max file size" },
              { value: "<1s", label: "Response start" },
            ].map(({ value, label }) => (
              <div key={label} className="text-center">
                <div className="text-sm sm:text-base font-bold text-foreground">{value}</div>
                <div className="mt-0.5 text-xs text-muted-foreground">{label}</div>
              </div>
            ))}
          </motion.div>
        </motion.div>
      </section>

      {/* ── Features Section ──────────────────────────────────── */}
      <section className="py-24 px-6 border-t border-border">
        <div className="mx-auto max-w-7xl">
          <div className="mb-16 text-center">
            <h2 className="text-3xl sm:text-4xl font-bold tracking-tight text-foreground">
              Everything you need for
              <span className="gradient-text"> document intelligence</span>
            </h2>
            <p className="mt-4 text-sm sm:text-base text-muted-foreground max-w-xl mx-auto">
              Production-ready RAG pipeline with a gorgeous interface, from upload to insight in seconds.
            </p>
          </div>

          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {features.map(({ icon: Icon, title, description, color, border, iconColor }) => (
              <div
                key={title}
                className={`group relative rounded-2xl border ${border} bg-card bg-gradient-to-br ${color} p-6 shadow-sm transition-all duration-300 hover:-translate-y-1 hover:shadow-md`}
              >
                <div className={`mb-4 flex h-11 w-11 items-center justify-center rounded-xl border ${border} bg-accent/40`}>
                  <Icon className={`h-5 w-5 ${iconColor}`} />
                </div>
                <h3 className="mb-2 text-base font-semibold text-foreground">{title}</h3>
                <p className="text-xs sm:text-sm leading-relaxed text-muted-foreground">{description}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* ── CTA Section ───────────────────────────────────────── */}
      <section className="py-24 px-6 border-t border-border bg-accent/10">
        <div className="mx-auto max-w-2xl text-center">
          <div className="relative rounded-3xl border border-primary/20 bg-card p-12 shadow-sm">
            <div className="absolute inset-0 rounded-3xl bg-gradient-to-br from-primary/5 to-transparent blur-xl pointer-events-none" />
            <div className="relative">
              <h2 className="text-3xl font-bold tracking-tight text-foreground">Ready to get started?</h2>
              <p className="mt-4 text-sm text-muted-foreground">Upload your first document and ask AI anything.</p>
              <Link
                href="/dashboard"
                className="mt-8 inline-flex items-center gap-2 rounded-2xl bg-primary text-primary-foreground px-8 py-4 text-sm font-semibold shadow-sm hover:bg-primary/95 transition-all hover:-translate-y-0.5"
              >
                Go to Dashboard
                <ArrowRight className="h-4 w-4" />
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
