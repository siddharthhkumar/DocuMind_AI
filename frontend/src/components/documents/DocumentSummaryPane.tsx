"use client";

import { motion } from "framer-motion";
import {
  X,
  Sparkles,
  Tag,
  CheckCircle2,
  ListTodo,
  BookOpen,
  Loader2,
  AlertCircle,
  FileText,
  Clock,
  HardDrive
} from "lucide-react";
import type { DocumentMetadata } from "@/types";
import { formatFileSize, getStatusColor } from "@/lib/utils";

interface DocumentSummaryPaneProps {
  document: DocumentMetadata | null;
  onClose: () => void;
}

export default function DocumentSummaryPane({ document, onClose }: DocumentSummaryPaneProps) {
  if (!document) return null;

  const isProcessing = document.status === "processing";
  const isFailed = document.status === "failed";
  const hasSummary = document.summary_executive && document.summary_executive.trim().length > 0;

  return (
    <motion.div
      initial={{ x: "100%", opacity: 0 }}
      animate={{ x: 0, opacity: 1 }}
      exit={{ x: "100%", opacity: 0 }}
      transition={{ type: "spring", damping: 25, stiffness: 200 }}
      className="fixed inset-y-16 right-0 z-40 flex w-full flex-col border-l border-border bg-card/85 backdrop-blur-lg shadow-2xl sm:w-105"
    >
      {/* Pane Header */}
      <div className="flex items-center justify-between border-b border-border p-5">
        <div className="min-w-0 flex-1">
          <div className="flex items-center gap-2">
            <FileText className="h-4 w-4 text-primary flex-shrink-0" />
            <h3 className="truncate text-sm font-bold text-foreground" title={document.title || document.original_filename}>
              {document.title || document.original_filename}
            </h3>
          </div>
          <p className="mt-1 text-[10px] text-muted-foreground flex items-center gap-1.5">
            <HardDrive className="h-3 w-3" />
            {formatFileSize(document.file_size_bytes)} · {document.document_type.toUpperCase()}
          </p>
        </div>
        <button
          onClick={onClose}
          className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-accent hover:text-foreground transition-colors cursor-pointer"
          title="Close details"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Scrollable Summary details */}
      <div className="flex-1 overflow-y-auto p-5 space-y-6 scrollbar-thin scrollbar-thumb-border">
        {/* Status indicator row */}
        <div className="flex items-center justify-between rounded-xl border border-border/40 bg-accent/20 px-4 py-3">
          <span className="text-[11px] text-muted-foreground">Document Status</span>
          <div className={`flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[10px] font-bold uppercase tracking-wider ${getStatusColor(document.status)}`}>
            {isProcessing ? (
              <Loader2 className="h-3 w-3 animate-spin" />
            ) : isFailed ? (
              <AlertCircle className="h-3 w-3" />
            ) : (
              <CheckCircle2 className="h-3 w-3" />
            )}
            {document.status}
          </div>
        </div>

        {/* Processing State */}
        {isProcessing && (
          <div className="flex flex-col items-center justify-center py-20 text-center space-y-4">
            <div className="relative">
              <div className="h-12 w-12 rounded-full border border-indigo-500/20 bg-indigo-500/5" />
              <Loader2 className="absolute inset-0 m-auto h-6 w-6 text-indigo-500 animate-spin" />
            </div>
            <div>
              <p className="text-sm font-semibold text-foreground">Analyzing document</p>
              <p className="text-xs text-muted-foreground mt-1 max-w-[240px] mx-auto">
                Gemini is extracting the summary, action items, and keywords in the background.
              </p>
            </div>
          </div>
        )}

        {/* Failed State */}
        {isFailed && (
          <div className="flex flex-col items-center justify-center py-20 text-center space-y-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-full border border-destructive/20 bg-destructive/5 text-destructive">
              <AlertCircle className="h-6 w-6" />
            </div>
            <div>
              <p className="text-sm font-semibold text-foreground">Processing failed</p>
              <p className="text-xs text-muted-foreground mt-1 max-w-[240px] mx-auto">
                Unable to parse text or generate embedding indices for this file.
              </p>
            </div>
          </div>
        )}

        {/* Ready State but summaries are loading */}
        {!isProcessing && !isFailed && !hasSummary && (
          <div className="flex flex-col items-center justify-center py-20 text-center space-y-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-full border border-amber-500/20 bg-amber-500/5 text-amber-500">
              <Clock className="h-6 w-6 animate-pulse" />
            </div>
            <div>
              <p className="text-sm font-semibold text-foreground">Summarizing content...</p>
              <p className="text-xs text-muted-foreground mt-1 max-w-[240px] mx-auto">
                This document is indexed, and its AI Summary will display here shortly.
              </p>
            </div>
          </div>
        )}

        {/* Summary Content Cards */}
        {!isProcessing && !isFailed && hasSummary && (
          <div className="space-y-4 animate-in fade-in slide-in-from-right-4 duration-300">
            {/* 1. Executive Summary Card */}
            <div className="rounded-2xl border border-border bg-card/40 p-5 shadow-sm hover:border-primary/20 transition-colors">
              <div className="flex items-center gap-2 mb-3 text-indigo-500 dark:text-indigo-400">
                <Sparkles className="h-4 w-4" />
                <h4 className="text-xs font-bold uppercase tracking-wider">Executive Summary</h4>
              </div>
              <p className="text-xs leading-relaxed text-foreground whitespace-pre-line">
                {document.summary_executive}
              </p>
            </div>

            {/* 2. Key Topics Card */}
            {document.summary_topics && document.summary_topics.length > 0 && (
              <div className="rounded-2xl border border-border bg-card/40 p-5 shadow-sm hover:border-primary/20 transition-colors">
                <div className="flex items-center gap-2 mb-3 text-purple-500 dark:text-purple-400">
                  <Tag className="h-4 w-4" />
                  <h4 className="text-xs font-bold uppercase tracking-wider">Key Topics Covered</h4>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {document.summary_topics.map((topic, idx) => (
                    <span
                      key={idx}
                      className="rounded-lg bg-purple-500/10 border border-purple-500/20 px-2.5 py-1 text-[11px] font-medium text-purple-600 dark:text-purple-400"
                    >
                      {topic}
                    </span>
                  ))}
                </div>
              </div>
            )}

            {/* 3. Important Findings Card */}
            {document.summary_findings && document.summary_findings.length > 0 && (
              <div className="rounded-2xl border border-border bg-card/40 p-5 shadow-sm hover:border-primary/20 transition-colors">
                <div className="flex items-center gap-2 mb-3 text-emerald-500 dark:text-emerald-400">
                  <CheckCircle2 className="h-4 w-4" />
                  <h4 className="text-xs font-bold uppercase tracking-wider">Important Findings</h4>
                </div>
                <ul className="space-y-2.5">
                  {document.summary_findings.map((finding, idx) => (
                    <li key={idx} className="flex items-start gap-2 text-xs text-foreground leading-relaxed">
                      <div className="mt-0.5 rounded bg-emerald-500/10 p-0.5">
                        <CheckCircle2 className="h-3 w-3 text-emerald-500" />
                      </div>
                      <span>{finding}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* 4. Action Items Card */}
            {document.summary_action_items && document.summary_action_items.length > 0 && (
              <div className="rounded-2xl border border-border bg-card/40 p-5 shadow-sm hover:border-primary/20 transition-colors">
                <div className="flex items-center gap-2 mb-3 text-amber-500 dark:text-amber-400">
                  <ListTodo className="h-4 w-4" />
                  <h4 className="text-xs font-bold uppercase tracking-wider">Action Items & Next Steps</h4>
                </div>
                <ul className="space-y-2.5">
                  {document.summary_action_items.map((item, idx) => (
                    <li key={idx} className="flex items-start gap-2 text-xs text-foreground leading-relaxed">
                      <div className="mt-0.5 rounded bg-amber-500/10 p-0.5">
                        <ListTodo className="h-3 w-3 text-amber-500" />
                      </div>
                      <span>{item}</span>
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {/* 5. Frequently Mentioned Terms Card */}
            {document.summary_terms && document.summary_terms.length > 0 && (
              <div className="rounded-2xl border border-border bg-card/40 p-5 shadow-sm hover:border-primary/20 transition-colors">
                <div className="flex items-center gap-2 mb-3 text-cyan-500 dark:text-cyan-400">
                  <BookOpen className="h-4 w-4" />
                  <h4 className="text-xs font-bold uppercase tracking-wider">Key Terms & Heuristics</h4>
                </div>
                <div className="flex flex-wrap gap-1.5">
                  {document.summary_terms.map((term, idx) => (
                    <span
                      key={idx}
                      className="rounded-lg bg-cyan-500/10 border border-cyan-500/20 px-2.5 py-1 text-[11px] font-medium text-cyan-600 dark:text-cyan-400"
                    >
                      {term}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}
