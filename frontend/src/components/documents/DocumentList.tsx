"use client";

import { Loader2, FileX, RefreshCw } from "lucide-react";
import DocumentCard from "./DocumentCard";
import type { DocumentMetadata } from "@/types";

interface DocumentListProps {
  documents: DocumentMetadata[];
  isLoading: boolean;
  error?: string | null;
  onDelete?: (id: string) => void;
  onRename?: (id: string, title: string) => void;
  onRefresh?: () => void;
  selectedIds?: string[];
  onSelect?: (id: string) => void;
  viewMode?: "grid" | "list";
}

export default function DocumentList({
  documents,
  isLoading,
  error,
  onDelete,
  onRename,
  onRefresh,
  selectedIds = [],
  onSelect,
  viewMode = "grid",
}: DocumentListProps) {
  if (isLoading) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4">
        <div className="relative">
          <div className="h-12 w-12 rounded-full border border-indigo-500/20 bg-indigo-500/5" />
          <Loader2 className="absolute inset-0 m-auto h-6 w-6 text-indigo-400 animate-spin" />
        </div>
        <p className="text-sm text-slate-500">Loading documents...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4">
        <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-red-500/20 bg-red-500/10">
          <FileX className="h-7 w-7 text-red-400" />
        </div>
        <div className="text-center">
          <p className="text-sm font-medium text-red-300">{error}</p>
          <p className="text-xs text-slate-600 mt-1">Please try again</p>
        </div>
        {onRefresh && (
          <button
            onClick={onRefresh}
            className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/5 px-4 py-2 text-sm text-slate-300 hover:bg-white/10 transition-colors cursor-pointer"
          >
            <RefreshCw className="h-4 w-4" />
            Retry
          </button>
        )}
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center py-24 gap-4">
        <div className="flex h-14 w-14 items-center justify-center rounded-2xl border border-white/5 bg-white/[0.02]">
          <FileX className="h-7 w-7 text-slate-600" />
        </div>
        <div className="text-center">
          <p className="text-sm font-medium text-slate-400">No documents yet</p>
          <p className="text-xs text-slate-600 mt-1">Upload your first document to get started</p>
        </div>
      </div>
    );
  }

  return (
    <div className={viewMode === "list" ? "flex flex-col gap-3" : "grid gap-4 sm:grid-cols-2 xl:grid-cols-3"}>
      {documents.map((doc) => (
        <DocumentCard
          key={doc.id}
          document={doc}
          onDelete={onDelete}
          onRename={onRename}
          selected={selectedIds.includes(doc.id)}
          onSelect={onSelect}
          viewMode={viewMode}
        />
      ))}
    </div>
  );
}
