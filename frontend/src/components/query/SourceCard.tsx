"use client";

import { useState } from "react";
import { FileText, X, Check, Copy } from "lucide-react";
import type { SourceChunk } from "@/types";
import { cn, formatFileSize, truncate } from "@/lib/utils";

interface SourceCardProps {
  source: SourceChunk;
  index: number;
}

const RELEVANCE_COLORS = [
  "border-emerald-500/20 bg-emerald-500/5 text-emerald-600 dark:text-emerald-400",
  "border-blue-500/20 bg-blue-500/5 text-blue-600 dark:text-blue-400",
  "border-purple-500/20 bg-purple-500/5 text-purple-600 dark:text-purple-400",
  "border-amber-500/20 bg-amber-500/5 text-amber-600 dark:text-amber-400",
];

export default function SourceCard({ source, index }: SourceCardProps) {
  const [isOpen, setIsOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const relevancePercent = Math.round(source.relevance_score * 100);
  const colorClass = RELEVANCE_COLORS[index % RELEVANCE_COLORS.length];

  const handleCopy = async (e: React.MouseEvent) => {
    e.stopPropagation();
    try {
      await navigator.clipboard.writeText(source.content);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error("Failed to copy source", err);
    }
  };

  return (
    <>
      {/* Clickable Card wrapper */}
      <div
        onClick={() => setIsOpen(true)}
        className={cn(
          "rounded-xl border p-3 transition-all hover:scale-[1.01] bg-card/60 shadow-sm cursor-pointer hover:bg-accent/40",
          colorClass.split(" ").slice(0, 2).join(" ")
        )}
      >
        {/* Header */}
        <div className="flex items-start gap-2 mb-2">
          <FileText className="h-3.5 w-3.5 flex-shrink-0 text-muted-foreground mt-0.5" />
          <div className="min-w-0 flex-1">
            <p className="truncate text-[11px] font-semibold text-foreground">
              {source.document_filename}
            </p>
            <div className="flex items-center gap-2 mt-0.5">
              {source.page_number && (
                <span className="text-[10px] text-muted-foreground">Page {source.page_number}</span>
              )}
              <span className="text-[10px] text-muted-foreground/80">Chunk #{source.chunk_index}</span>
            </div>
          </div>
          {/* Relevance badge */}
          <div className="flex-shrink-0 rounded-full bg-accent px-1.5 py-0.5">
            <span className="text-[10px] font-bold text-emerald-600 dark:text-emerald-400">{relevancePercent}%</span>
          </div>
        </div>

        {/* Relevance bar */}
        <div className="mb-2 h-0.5 w-full rounded-full bg-secondary">
          <div
            className="h-full rounded-full bg-gradient-to-r from-emerald-500 to-teal-500 transition-all"
            style={{ width: `${relevancePercent}%` }}
          />
        </div>

        {/* Content preview */}
        <p className="text-[11px] leading-relaxed text-muted-foreground">
          {truncate(source.content, 120)}
        </p>
      </div>

      {/* Citations Modal Overlay */}
      {isOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-background/80 p-4 backdrop-blur-sm animate-in fade-in duration-200"
          onClick={() => setIsOpen(false)}
        >
          <div
            className="relative w-full max-w-lg rounded-2xl border border-border bg-card p-6 shadow-2xl animate-in zoom-in-95 duration-200"
            onClick={(e) => e.stopPropagation()}
          >
            {/* Header info */}
            <div className="flex items-start justify-between gap-4 border-b border-border pb-4 mb-4">
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <FileText className="h-4.5 w-4.5 text-primary" />
                  <h3 className="truncate text-sm font-bold text-foreground">
                    {source.document_filename}
                  </h3>
                </div>
                <div className="flex items-center gap-2.5 mt-1.5 text-xs text-muted-foreground">
                  {source.page_number && (
                    <span>Page {source.page_number}</span>
                  )}
                  <span>Chunk Index: #{source.chunk_index}</span>
                  <span className="rounded-full bg-emerald-500/10 border border-emerald-500/20 px-2 py-0.5 text-[10px] font-bold text-emerald-600 dark:text-emerald-400">
                    Relevance Score: {relevancePercent}%
                  </span>
                </div>
              </div>

              {/* Action buttons */}
              <div className="flex items-center gap-1.5 flex-shrink-0">
                <button
                  onClick={handleCopy}
                  className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-accent hover:text-foreground transition-colors cursor-pointer"
                  title="Copy text snippet"
                >
                  {copied ? (
                    <Check className="h-4 w-4 text-emerald-400" />
                  ) : (
                    <Copy className="h-4 w-4" />
                  )}
                </button>
                <button
                  onClick={() => setIsOpen(false)}
                  className="rounded-lg border border-border p-1.5 text-muted-foreground hover:bg-accent hover:text-foreground transition-colors cursor-pointer"
                  title="Close modal"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
            </div>

            {/* Scrollable Content */}
            <div className="max-h-72 overflow-y-auto rounded-xl border border-border bg-accent/30 p-4 scrollbar-thin scrollbar-thumb-border">
              <p className="text-xs leading-relaxed text-foreground whitespace-pre-wrap font-mono">
                {source.content}
              </p>
            </div>

            {/* Bottom info */}
            <div className="mt-4 flex items-center justify-between text-[10px] text-muted-foreground">
              <span>Grounding context source</span>
              <span>Relevance calculated by Vector Embeddings</span>
            </div>
          </div>
        </div>
      )}
    </>
  );
}
