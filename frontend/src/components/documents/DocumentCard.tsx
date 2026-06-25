"use client";

import { useState } from "react";
import { motion } from "framer-motion";
import { FileText, File, Trash2, Clock, Tag, CheckCircle, Loader2, AlertCircle, Hash, Edit, Check, X } from "lucide-react";
import { cn, formatFileSize, formatRelativeTime, getStatusColor, truncate } from "@/lib/utils";
import type { DocumentMetadata } from "@/types";

interface DocumentCardProps {
  document: DocumentMetadata;
  onDelete?: (id: string) => void;
  onRename?: (id: string, title: string) => void;
  selected?: boolean;
  onSelect?: (id: string) => void;
  viewMode?: "grid" | "list";
}

const typeIcons: Record<string, React.ReactNode> = {
  pdf: <FileText className="h-5 w-5 text-red-500 dark:text-red-400" />,
  docx: <FileText className="h-5 w-5 text-blue-500 dark:text-blue-400" />,
  txt: <File className="h-5 w-5 text-slate-500 dark:text-slate-400" />,
};

const typeColors: Record<string, string> = {
  pdf: "border-red-500/20 bg-red-500/5",
  docx: "border-blue-500/20 bg-blue-500/5",
  txt: "border-slate-500/20 bg-slate-500/5",
};

const StatusIcon = ({ status }: { status: string }) => {
  if (status === "ready") return <CheckCircle className="h-3.5 w-3.5 text-emerald-500 dark:text-emerald-400" />;
  if (status === "processing") return <Loader2 className="h-3.5 w-3.5 text-amber-500 dark:text-amber-400 animate-spin" />;
  return <AlertCircle className="h-3.5 w-3.5 text-red-500 dark:text-red-400" />;
};

export default function DocumentCard({
  document,
  onDelete,
  onRename,
  selected,
  onSelect,
  viewMode = "grid",
}: DocumentCardProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [editTitle, setEditTitle] = useState(document.title || document.original_filename);

  const handleSaveRename = () => {
    if (editTitle.trim() && editTitle.trim() !== (document.title || document.original_filename)) {
      onRename?.(document.id, editTitle.trim());
    }
    setIsEditing(false);
  };

  // ── List View Render ───────────────────────────────────────────────
  if (viewMode === "list") {
    return (
      <motion.div
        layout
        initial={{ opacity: 0, y: 5 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: 5 }}
        whileHover={{ x: 2 }}
        transition={{ duration: 0.2 }}
        className={cn(
          "group relative flex items-center justify-between gap-4 rounded-xl border p-4 transition-all duration-300 cursor-pointer shadow-sm",
          "bg-card hover:bg-accent/40 backdrop-blur-sm",
          selected
            ? "border-primary shadow-md shadow-primary/5"
            : "border-border hover:border-muted-foreground/35"
        )}
        onClick={() => onSelect?.(document.id)}
      >
        {/* Active background tint */}
        {selected && (
          <div className="absolute inset-0 rounded-xl bg-gradient-to-r from-primary/5 to-transparent pointer-events-none" />
        )}

        <div className="flex items-center gap-3.5 min-w-0 flex-1">
          {/* Document type Icon */}
          <div className={cn(
            "flex h-9 w-9 flex-shrink-0 items-center justify-center rounded-lg border",
            typeColors[document.document_type] || typeColors.txt
          )}>
            {typeIcons[document.document_type] || typeIcons.txt}
          </div>

          {/* Core Info grid */}
          <div className="min-w-0 flex-1 md:grid md:grid-cols-12 md:gap-4 md:items-center">
            {/* Title / Rename input */}
            <div className="min-w-0 col-span-5">
              {isEditing ? (
                <div className="flex items-center gap-1.5" onClick={(e) => e.stopPropagation()}>
                  <input
                    type="text"
                    value={editTitle}
                    onChange={(e) => setEditTitle(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        handleSaveRename();
                      } else if (e.key === "Escape") {
                        setIsEditing(false);
                      }
                    }}
                    className="rounded border border-primary bg-background px-2.5 py-1 text-xs text-foreground focus:outline-none w-full"
                    autoFocus
                  />
                  <button
                    onClick={handleSaveRename}
                    className="flex h-6 w-6 items-center justify-center rounded bg-primary text-primary-foreground hover:bg-primary/95 cursor-pointer flex-shrink-0"
                  >
                    <Check className="h-3 w-3" />
                  </button>
                  <button
                    onClick={() => setIsEditing(false)}
                    className="flex h-6 w-6 items-center justify-center rounded border border-border bg-card text-muted-foreground hover:bg-accent cursor-pointer flex-shrink-0"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </div>
              ) : (
                <h3 className="truncate text-sm font-semibold text-foreground" title={document.title || document.original_filename}>
                  {document.title || document.original_filename}
                </h3>
              )}
            </div>

            {/* Size & Type */}
            <div className="col-span-2 hidden md:block text-xs text-muted-foreground">
              {document.document_type.toUpperCase()} · {formatFileSize(document.file_size_bytes)}
            </div>

            {/* Status */}
            <div className="col-span-2 hidden md:flex items-center">
              <div className={cn(
                "flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium",
                getStatusColor(document.status)
              )}>
                <StatusIcon status={document.status} />
                <span className="capitalize">{document.status}</span>
              </div>
            </div>

            {/* Page count / chunk metrics */}
            <div className="col-span-3 hidden md:flex items-center gap-2">
              {document.page_count !== undefined && document.page_count > 0 && (
                <span className="text-[11px] text-muted-foreground bg-accent/40 border border-border/60 px-2 py-0.5 rounded-md">
                  {document.page_count} page{document.page_count !== 1 ? "s" : ""}
                </span>
              )}
              {document.chunk_count > 0 && (
                <span className="text-[11px] text-muted-foreground bg-accent/40 border border-border/60 px-2 py-0.5 rounded-md">
                  {document.chunk_count} chunks
                </span>
              )}
            </div>
          </div>
        </div>

        {/* Right controls */}
        <div className="flex items-center gap-3.5 flex-shrink-0">
          <div className="md:hidden">
            <StatusIcon status={document.status} />
          </div>

          <div className="hidden lg:flex items-center gap-1 text-[11px] text-muted-foreground font-mono">
            <Clock className="h-3 w-3" />
            {formatRelativeTime(document.created_at)}
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
            {onRename && !isEditing && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  setIsEditing(true);
                  setEditTitle(document.title || document.original_filename);
                }}
                className="rounded-lg p-1.5 text-muted-foreground hover:bg-primary/10 hover:text-primary transition-all cursor-pointer"
                title="Rename document"
              >
                <Edit className="h-3.5 w-3.5" />
              </button>
            )}
            {onDelete && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(document.id);
                }}
                className="rounded-lg p-1.5 text-muted-foreground hover:bg-destructive/10 hover:text-destructive transition-all duration-200 cursor-pointer"
                title="Delete document"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>
      </motion.div>
    );
  }

  // ── Grid View Render ───────────────────────────────────────────────
  return (
    <motion.div
      layout
      initial={{ opacity: 0, scale: 0.95 }}
      animate={{ opacity: 1, scale: 1 }}
      exit={{ opacity: 0, scale: 0.95 }}
      whileHover={{ y: -2 }}
      transition={{ duration: 0.2 }}
      className={cn(
        "group relative rounded-2xl border transition-all duration-300 cursor-pointer shadow-sm",
        "bg-card hover:bg-accent/40 backdrop-blur-sm",
        selected
          ? "border-primary shadow-md shadow-primary/5"
          : "border-border hover:border-muted-foreground/30"
      )}
      onClick={() => onSelect?.(document.id)}
    >
      {/* Selection indicator */}
      {selected && (
        <div className="absolute inset-0 rounded-2xl bg-gradient-to-br from-primary/10 to-transparent pointer-events-none" />
      )}

      <div className="relative p-5">
        {/* Header */}
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3 min-w-0 flex-1">
            <div className={cn(
              "flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-xl border",
              typeColors[document.document_type] || typeColors.txt
            )}>
              {typeIcons[document.document_type] || typeIcons.txt}
            </div>
            <div className="min-w-0 flex-1">
              {isEditing ? (
                <div className="flex items-center gap-1.5" onClick={(e) => e.stopPropagation()}>
                  <input
                    type="text"
                    value={editTitle}
                    onChange={(e) => setEditTitle(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter") {
                        handleSaveRename();
                      } else if (e.key === "Escape") {
                        setIsEditing(false);
                      }
                    }}
                    className="rounded border border-primary bg-background px-2.5 py-1 text-xs text-foreground focus:outline-none w-full"
                    autoFocus
                  />
                  <button
                    onClick={handleSaveRename}
                    className="flex h-6 w-6 items-center justify-center rounded bg-primary text-primary-foreground hover:bg-primary/95 cursor-pointer flex-shrink-0"
                  >
                    <Check className="h-3 w-3" />
                  </button>
                  <button
                    onClick={() => setIsEditing(false)}
                    className="flex h-6 w-6 items-center justify-center rounded border border-border bg-card text-muted-foreground hover:bg-accent cursor-pointer flex-shrink-0"
                  >
                    <X className="h-3 w-3" />
                  </button>
                </div>
              ) : (
                <h3 className="truncate text-sm font-semibold text-foreground">
                  {truncate(document.title || document.original_filename, 36)}
                </h3>
              )}
              <p className="text-xs text-muted-foreground mt-0.5">
                {document.document_type.toUpperCase()} · {formatFileSize(document.file_size_bytes)}
              </p>
            </div>
          </div>

          {/* Action buttons */}
          <div className="flex items-center gap-1 flex-shrink-0 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
            {onRename && !isEditing && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  setIsEditing(true);
                  setEditTitle(document.title || document.original_filename);
                }}
                className="rounded-lg p-1.5 text-muted-foreground hover:bg-primary/10 hover:text-primary transition-all cursor-pointer"
                title="Rename document"
              >
                <Edit className="h-3.5 w-3.5" />
              </button>
            )}
            {onDelete && (
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  onDelete(document.id);
                }}
                className="rounded-lg p-1.5 text-muted-foreground hover:bg-destructive/10 hover:text-destructive transition-all duration-200 cursor-pointer"
                title="Delete document"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            )}
          </div>
        </div>

        {/* Description */}
        {document.description && (
          <p className="mt-3 text-xs text-muted-foreground leading-relaxed">
            {truncate(document.description, 80)}
          </p>
        )}

        {/* Stats row */}
        <div className="mt-4 flex items-center gap-2 flex-wrap">
          {/* Status */}
          <div className={cn(
            "flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium",
            getStatusColor(document.status)
          )}>
            <StatusIcon status={document.status} />
            <span className="capitalize">{document.status}</span>
          </div>

          {/* Page count */}
          {document.page_count !== undefined && document.page_count > 0 && (
            <div className="flex items-center gap-1.5 rounded-full border border-border bg-accent/40 px-2.5 py-1">
              <FileText className="h-3 w-3 text-muted-foreground" />
              <span className="text-[11px] text-muted-foreground">
                {document.page_count} page{document.page_count !== 1 ? "s" : ""}
              </span>
            </div>
          )}

          {/* Chunks */}
          {document.chunk_count > 0 && (
            <div className="flex items-center gap-1.5 rounded-full border border-border bg-accent/40 px-2.5 py-1">
              <Hash className="h-3 w-3 text-muted-foreground" />
              <span className="text-[11px] text-muted-foreground">{document.chunk_count} chunks</span>
            </div>
          )}

          {/* Date */}
          <div className="ml-auto flex items-center gap-1 mt-0.5">
            <Clock className="h-3 w-3 text-muted-foreground" />
            <span className="text-[11px] text-muted-foreground">
              {formatRelativeTime(document.created_at)}
            </span>
          </div>
        </div>

        {/* Tags */}
        {document.tags.length > 0 && (
          <div className="mt-3 flex flex-wrap gap-1.5">
            {document.tags.slice(0, 3).map((tag) => (
              <span
                key={tag}
                className="flex items-center gap-1 rounded-full bg-primary/10 border border-primary/20 px-2 py-0.5 text-[10px] font-medium text-primary"
              >
                <Tag className="h-2.5 w-2.5" />
                {tag}
              </span>
            ))}
            {document.tags.length > 3 && (
              <span className="text-[10px] text-muted-foreground">+{document.tags.length - 3} more</span>
            )}
          </div>
        )}
      </div>
    </motion.div>
  );
}
