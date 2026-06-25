"use client";

import { motion, Variants } from "framer-motion";
import { FileText, MessageSquare, Database, TrendingUp, Upload, ArrowRight, Zap, RefreshCw } from "lucide-react";
import Link from "next/link";
import { useDocuments } from "@/hooks/useDocuments";
import { formatFileSize, formatRelativeTime } from "@/lib/utils";
import Sidebar from "@/components/layout/Sidebar";

// Subtle animation settings for framer-motion
const containerVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: {
      staggerChildren: 0.08,
    },
  },
};

const itemVariants: Variants = {
  hidden: { y: 15, opacity: 0 },
  visible: {
    y: 0,
    opacity: 1,
    transition: {
      type: "spring",
      stiffness: 100,
      damping: 15,
    },
  },
};

export default function DashboardPage() {
  const { documents, total, isLoading, fetchDocuments } = useDocuments();

  const readyDocs = documents.filter((d) => d.status === "ready");
  const totalChunks = readyDocs.reduce((sum, d) => sum + d.chunk_count, 0);
  const totalSize = documents.reduce((sum, d) => sum + d.file_size_bytes, 0);

  // Storage calculation (e.g. limit of 500MB)
  const maxStorage = 500 * 1024 * 1024;
  const storagePercentage = Math.min((totalSize / maxStorage) * 100, 100);

  const stats = [
    {
      label: "Total Documents",
      value: total,
      icon: FileText,
      color: "text-indigo-500 dark:text-indigo-400",
      bg: "bg-indigo-500/5 dark:bg-indigo-500/10 border-indigo-500/20",
    },
    {
      label: "Indexed Chunks",
      value: totalChunks.toLocaleString(),
      icon: Database,
      color: "text-purple-500 dark:text-purple-400",
      bg: "bg-purple-500/5 dark:bg-purple-500/10 border-purple-500/20",
    },
    {
      label: "Storage Used",
      value: formatFileSize(totalSize),
      icon: TrendingUp,
      color: "text-cyan-500 dark:text-cyan-400",
      bg: "bg-cyan-500/5 dark:bg-cyan-500/10 border-cyan-500/20",
    },
    {
      label: "Ready for Q&A",
      value: readyDocs.length,
      icon: MessageSquare,
      color: "text-emerald-500 dark:text-emerald-400",
      bg: "bg-emerald-500/5 dark:bg-emerald-500/10 border-emerald-500/20",
    },
  ];

  return (
    <div className="flex min-h-[calc(100vh-4rem)]">
      <Sidebar />
      <div className="relative flex-1 lg:pl-60">
        {/* Glow ambient effects */}
        <div className="pointer-events-none absolute inset-x-0 top-0 -z-10 h-96 overflow-hidden">
          <div className="absolute top-0 right-1/4 h-80 w-80 rounded-full bg-indigo-500/5 blur-[100px]" />
          <div className="absolute -top-10 left-10 h-72 w-72 rounded-full bg-purple-500/5 blur-[90px]" />
        </div>

        <motion.div
          className="mx-auto max-w-5xl px-6 py-10"
          initial="hidden"
          animate="visible"
          variants={containerVariants}
        >
          {/* Header */}
          <motion.div className="mb-10 flex items-center justify-between" variants={itemVariants}>
            <div>
              <div className="flex items-center gap-2 mb-2">
                <div className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
                <span className="text-[10px] font-semibold text-emerald-500 uppercase tracking-widest">
                  Live Workspace
                </span>
              </div>
              <h1 className="text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl">
                Dashboard
              </h1>
              <p className="mt-2 text-sm text-muted-foreground">
                Welcome back! Here is a summary of your workspace assets and activity.
              </p>
            </div>
            <button
              onClick={() => fetchDocuments()}
              className="flex h-10 w-10 items-center justify-center rounded-xl border border-border bg-card text-muted-foreground hover:text-foreground hover:bg-accent transition-colors"
              title="Refresh Workspace"
            >
              <RefreshCw className="h-4 w-4" />
            </button>
          </motion.div>

          {/* Stats Grid */}
          <motion.div
            className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4 mb-8"
            variants={containerVariants}
          >
            {stats.map(({ label, value, icon: Icon, color, bg }) => (
              <motion.div
                key={label}
                className={`relative rounded-2xl border p-5 bg-card text-card-foreground shadow-sm transition-all hover:shadow-md hover:border-primary/20`}
                variants={itemVariants}
                whileHover={{ y: -2 }}
              >
                <div className="flex items-center justify-between mb-3">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                    {label}
                  </span>
                  <div className={`flex h-8 w-8 items-center justify-center rounded-lg ${bg.split(" ")[0]} border border-transparent`}>
                    <Icon className={`h-4 w-4 ${color}`} />
                  </div>
                </div>
                {isLoading ? (
                  <div className="h-8 w-24 rounded-lg bg-muted animate-pulse" />
                ) : (
                  <div className={`text-2xl font-bold tracking-tight text-foreground`}>{value}</div>
                )}
              </motion.div>
            ))}
          </motion.div>

          {/* Two Column Layout */}
          <div className="grid gap-6 md:grid-cols-3 mb-8">
            {/* Quick Actions & Usage (Col Span 2) */}
            <div className="md:col-span-2 space-y-6">
              {/* Quick Actions */}
              <motion.div className="grid gap-4 sm:grid-cols-2" variants={itemVariants}>
                <Link
                  href="/documents"
                  className="group flex items-center gap-4 rounded-2xl border border-border bg-card p-6 shadow-sm hover:shadow-md hover:border-indigo-500/30 transition-all"
                >
                  <div className="flex h-12 w-12 flex-shrink-0 items-center justify-center rounded-2xl border border-indigo-500/10 bg-indigo-500/5 dark:bg-indigo-500/10">
                    <Upload className="h-5 w-5 text-indigo-500 dark:text-indigo-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-foreground truncate">Upload Files</h3>
                    <p className="mt-0.5 text-xs text-muted-foreground truncate">
                      Add PDF, DOCX, or TXT formats
                    </p>
                  </div>
                  <ArrowRight className="h-4 w-4 text-muted-foreground transition-transform group-hover:translate-x-1 group-hover:text-indigo-500" />
                </Link>

                <Link
                  href="/query"
                  className="group flex items-center gap-4 rounded-2xl border border-border bg-card p-6 shadow-sm hover:shadow-md hover:border-purple-500/30 transition-all"
                >
                  <div className="flex h-12 w-12 flex-shrink-0 items-center justify-center rounded-2xl border border-purple-500/10 bg-purple-500/5 dark:bg-purple-500/10">
                    <Zap className="h-5 w-5 text-purple-500 dark:text-purple-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="font-semibold text-foreground truncate">Ask DocuMind AI</h3>
                    <p className="mt-0.5 text-xs text-muted-foreground truncate">
                      Ask natural language questions
                    </p>
                  </div>
                  <ArrowRight className="h-4 w-4 text-muted-foreground transition-transform group-hover:translate-x-1 group-hover:text-purple-500" />
                </Link>
              </motion.div>

              {/* Usage & Analytics Card */}
              <motion.div
                className="rounded-2xl border border-border bg-card p-6 shadow-sm"
                variants={itemVariants}
              >
                <h3 className="text-sm font-semibold text-foreground mb-4">Workspace Usage</h3>
                <div className="space-y-4">
                  <div>
                    <div className="flex justify-between text-xs text-muted-foreground mb-1.5">
                      <span>Cloud Storage Used</span>
                      <span>
                        {formatFileSize(totalSize)} of 500 MB (
                        {storagePercentage.toFixed(1)}%)
                      </span>
                    </div>
                    <div className="h-2 w-full bg-secondary rounded-full overflow-hidden">
                      <motion.div
                        className="h-full bg-gradient-to-r from-indigo-500 to-purple-600 rounded-full"
                        initial={{ width: 0 }}
                        animate={{ width: `${storagePercentage}%` }}
                        transition={{ duration: 0.8, ease: "easeOut" }}
                      />
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-4 pt-2">
                    <div className="rounded-xl bg-secondary/50 p-3.5 border border-border/40">
                      <span className="text-[10px] uppercase font-bold text-muted-foreground block mb-1">
                        Average File Size
                      </span>
                      <span className="text-base font-bold text-foreground">
                        {total > 0 ? formatFileSize(totalSize / total) : "0 KB"}
                      </span>
                    </div>
                    <div className="rounded-xl bg-secondary/50 p-3.5 border border-border/40">
                      <span className="text-[10px] uppercase font-bold text-muted-foreground block mb-1">
                        Average Chunks per Doc
                      </span>
                      <span className="text-base font-bold text-foreground">
                        {total > 0 ? Math.round(totalChunks / total) : 0} Chunks
                      </span>
                    </div>
                  </div>
                </div>
              </motion.div>
            </div>

            {/* Recent Activity List (Col Span 1) */}
            <motion.div
              className="rounded-2xl border border-border bg-card p-6 shadow-sm flex flex-col"
              variants={itemVariants}
            >
              <div className="mb-4 flex items-center justify-between">
                <h3 className="text-sm font-semibold text-foreground">Recent Documents</h3>
                <Link
                  href="/documents"
                  className="flex items-center gap-1 text-xs text-primary hover:underline transition-colors"
                >
                  View all <ArrowRight className="h-3 w-3" />
                </Link>
              </div>

              {isLoading ? (
                <div className="space-y-3 flex-1">
                  {[...Array(4)].map((_, i) => (
                    <div key={i} className="h-14 rounded-xl bg-muted animate-pulse" />
                  ))}
                </div>
              ) : documents.length === 0 ? (
                <div className="rounded-xl border border-dashed border-border p-6 text-center my-auto">
                  <FileText className="mx-auto mb-2.5 h-8 w-8 text-muted-foreground/60" />
                  <p className="text-xs text-muted-foreground">No documents uploaded yet</p>
                  <Link
                    href="/documents"
                    className="mt-2 inline-block text-xs font-semibold text-primary hover:underline"
                  >
                    Get started →
                  </Link>
                </div>
              ) : (
                <div className="space-y-3 overflow-y-auto max-h-[260px] pr-1">
                  {documents.slice(0, 4).map((doc) => (
                    <div
                      key={doc.id}
                      className="flex items-center gap-3 rounded-xl border border-border/40 bg-accent/20 px-3.5 py-3 transition-colors hover:bg-accent/40"
                    >
                      <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-primary/10">
                        <FileText className="h-4 w-4 text-primary" />
                      </div>
                      <div className="min-w-0 flex-1">
                        <p className="truncate text-xs font-medium text-foreground">
                          {doc.title || doc.original_filename}
                        </p>
                        <p className="text-[10px] text-muted-foreground">
                          {formatFileSize(doc.file_size_bytes)} • {formatRelativeTime(doc.created_at)}
                        </p>
                      </div>
                      <div className="flex-shrink-0">
                        <div
                          className={`h-1.5 w-1.5 rounded-full ${
                            doc.status === "ready"
                              ? "bg-emerald-500"
                              : doc.status === "processing"
                              ? "bg-amber-500 animate-pulse"
                              : "bg-red-500"
                          }`}
                          title={doc.status}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </motion.div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
