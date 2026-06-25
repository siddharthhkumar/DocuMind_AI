"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence, Variants } from "framer-motion";
import { useDocuments } from "@/hooks/useDocuments";
import UploadZone from "@/components/documents/UploadZone";
import DocumentList from "@/components/documents/DocumentList";
import DocumentSummaryPane from "@/components/documents/DocumentSummaryPane";
import Sidebar from "@/components/layout/Sidebar";
import { RefreshCw, FileText, Search, LayoutGrid, List, SlidersHorizontal, Eye } from "lucide-react";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const pageVariants: Variants = {
  hidden: { opacity: 0, y: 10 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.4, ease: "easeOut" },
  },
};

export default function DocumentsPage() {
  const {
    documents,
    total,
    isLoading,
    error,
    uploadState,
    uploadDocument,
    deleteDocument,
    renameDocument,
    refreshDocument,
    fetchDocuments,
  } = useDocuments();

  // Component States
  const [showUpload, setShowUpload] = useState(false);
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [searchQuery, setSearchQuery] = useState("");
  const [sortBy, setSortBy] = useState("newest");
  const [typeFilter, setTypeFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [selectedDocId, setSelectedDocId] = useState<string | null>(null);

  // Background polling for documents in processing state
  const processingDocs = documents.filter((d) => d.status === "processing");
  useEffect(() => {
    if (processingDocs.length === 0) return;

    const interval = setInterval(() => {
      processingDocs.forEach((doc) => {
        refreshDocument(doc.id);
      });
    }, 3000);

    return () => clearInterval(interval);
  }, [processingDocs, refreshDocument]);

  const handleUpload = async (
    file: File,
    metadata: { title?: string; description?: string }
  ) => {
    const result = await uploadDocument(file, metadata);
    if (result) {
      toast.success(`"${file.name}" uploaded! Processing in background...`);
      setShowUpload(false);
    }
  };

  const handleDelete = async (id: string) => {
    const ok = await deleteDocument(id);
    if (ok) {
      toast.success(`Document deleted`);
      if (selectedDocId === id) {
        setSelectedDocId(null);
      }
    }
  };

  // Client-side filtering & sorting
  const filteredAndSortedDocs = documents
    .filter((doc) => {
      const titleText = doc.title || doc.original_filename;
      const matchesSearch = titleText.toLowerCase().includes(searchQuery.toLowerCase());
      const matchesType = typeFilter === "all" || doc.document_type === typeFilter;
      const matchesStatus = statusFilter === "all" || doc.status === statusFilter;
      return matchesSearch && matchesType && matchesStatus;
    })
    .sort((a, b) => {
      if (sortBy === "newest") {
        return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
      }
      if (sortBy === "oldest") {
        return new Date(a.created_at).getTime() - new Date(b.created_at).getTime();
      }
      if (sortBy === "name-asc") {
        const titleA = a.title || a.original_filename;
        const titleB = b.title || b.original_filename;
        return titleA.localeCompare(titleB);
      }
      if (sortBy === "name-desc") {
        const titleA = a.title || a.original_filename;
        const titleB = b.title || b.original_filename;
        return titleB.localeCompare(titleA);
      }
      if (sortBy === "size-desc") {
        return b.file_size_bytes - a.file_size_bytes;
      }
      if (sortBy === "size-asc") {
        return a.file_size_bytes - b.file_size_bytes;
      }
      if (sortBy === "pages-desc") {
        return (b.page_count || 0) - (a.page_count || 0);
      }
      if (sortBy === "pages-asc") {
        return (a.page_count || 0) - (b.page_count || 0);
      }
      return 0;
    });

  const selectedDocument = documents.find((d) => d.id === selectedDocId) || null;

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
          className={cn("mx-auto max-w-5xl px-6 py-10 transition-all duration-300", selectedDocId && "lg:pr-110 lg:max-w-none")}
          initial="hidden"
          animate="visible"
          variants={pageVariants}
        >
          {/* Page Title & Upload button header */}
          <div className="mb-8 flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl">
                Documents
              </h1>
              <p className="mt-1.5 text-sm text-muted-foreground">
                {total} document{total !== 1 ? "s" : ""} in your active library workspace.
              </p>
            </div>
            <div className="flex items-center gap-3">
              <button
                onClick={() => fetchDocuments()}
                className="flex h-10 w-10 items-center justify-center rounded-xl border border-border bg-card text-muted-foreground hover:text-foreground hover:bg-accent transition-all cursor-pointer active:scale-95"
                title="Refresh Documents"
              >
                <RefreshCw className="h-4 w-4" />
              </button>
              <button
                onClick={() => setShowUpload(!showUpload)}
                className={cn(
                  "flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition-all cursor-pointer active:scale-95",
                  showUpload
                    ? "border border-border bg-card text-muted-foreground hover:bg-accent"
                    : "bg-primary text-primary-foreground shadow-sm hover:bg-primary/95 hover:-translate-y-0.5"
                )}
              >
                <FileText className="h-4 w-4" />
                {showUpload ? "Cancel" : "Upload Document"}
              </button>
            </div>
          </div>

          {/* Upload Zone container */}
          <AnimatePresence>
            {showUpload && (
              <motion.div
                initial={{ height: 0, opacity: 0 }}
                animate={{ height: "auto", opacity: 1 }}
                exit={{ height: 0, opacity: 0 }}
                transition={{ duration: 0.3, ease: "easeInOut" }}
                className="mb-8 overflow-hidden"
              >
                <div className="rounded-2xl border border-border bg-card p-6 shadow-sm">
                  <h2 className="mb-4 text-sm font-semibold text-foreground">
                    Upload New Document
                  </h2>
                  <UploadZone
                    onUpload={handleUpload}
                    isUploading={uploadState.isUploading}
                    progress={uploadState.progress}
                    error={uploadState.error}
                  />
                </div>
              </motion.div>
            )}
          </AnimatePresence>

          {/* Sorting / Filtering Controls Panel */}
          <div className="mb-6 rounded-2xl border border-border bg-card/60 p-4 shadow-sm backdrop-blur-md space-y-4">
            <div className="flex flex-col md:flex-row gap-4 items-center justify-between">
              {/* Search bar */}
              <div className="relative w-full md:w-80">
                <Search className="absolute left-3.5 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
                <input
                  type="text"
                  placeholder="Search documents by name..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="w-full rounded-xl border border-border bg-background py-2 pl-10 pr-4 text-sm text-foreground placeholder:text-muted-foreground focus:border-primary/50 focus:outline-none focus:ring-1 focus:ring-primary/20"
                />
              </div>

              {/* Advanced Controls */}
              <div className="flex flex-wrap items-center gap-3 w-full md:w-auto justify-end">
                {/* Type Filter */}
                <div className="flex items-center gap-1.5">
                  <span className="text-xs text-muted-foreground hidden sm:inline">Format:</span>
                  <select
                    value={typeFilter}
                    onChange={(e) => setTypeFilter(e.target.value)}
                    className="rounded-xl border border-border bg-background px-3 py-1.5 text-xs font-semibold text-foreground focus:outline-none focus:ring-1 focus:ring-primary"
                  >
                    <option value="all">All Formats</option>
                    <option value="pdf">PDF</option>
                    <option value="docx">DOCX</option>
                    <option value="txt">TXT</option>
                  </select>
                </div>

                {/* Status Filter */}
                <div className="flex items-center gap-1.5">
                  <span className="text-xs text-muted-foreground hidden sm:inline">Status:</span>
                  <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value)}
                    className="rounded-xl border border-border bg-background px-3 py-1.5 text-xs font-semibold text-foreground focus:outline-none focus:ring-1 focus:ring-primary"
                  >
                    <option value="all">All Statuses</option>
                    <option value="ready">Ready</option>
                    <option value="processing">Processing</option>
                    <option value="failed">Failed</option>
                  </select>
                </div>

                {/* Sort selector */}
                <div className="flex items-center gap-1.5">
                  <SlidersHorizontal className="h-3.5 w-3.5 text-muted-foreground" />
                  <select
                    value={sortBy}
                    onChange={(e) => setSortBy(e.target.value)}
                    className="rounded-xl border border-border bg-background px-3 py-1.5 text-xs font-semibold text-foreground focus:outline-none focus:ring-1 focus:ring-primary"
                  >
                    <option value="newest">Newest First</option>
                    <option value="oldest">Oldest First</option>
                    <option value="name-asc">Name (A-Z)</option>
                    <option value="name-desc">Name (Z-A)</option>
                    <option value="size-desc">Size (Large - Small)</option>
                    <option value="size-asc">Size (Small - Large)</option>
                    <option value="pages-desc">Page Count (High - Low)</option>
                    <option value="pages-asc">Page Count (Low - High)</option>
                  </select>
                </div>

                {/* Grid/List toggles */}
                <div className="flex items-center border border-border rounded-xl bg-background p-1 gap-0.5">
                  <button
                    onClick={() => setViewMode("grid")}
                    className={cn(
                      "rounded-lg p-1 transition-colors cursor-pointer",
                      viewMode === "grid"
                        ? "bg-primary/10 text-primary"
                        : "text-muted-foreground hover:text-foreground"
                    )}
                    title="Grid view"
                  >
                    <LayoutGrid className="h-4 w-4" />
                  </button>
                  <button
                    onClick={() => setViewMode("list")}
                    className={cn(
                      "rounded-lg p-1 transition-colors cursor-pointer",
                      viewMode === "list"
                        ? "bg-primary/10 text-primary"
                        : "text-muted-foreground hover:text-foreground"
                    )}
                    title="List view"
                  >
                    <List className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>

            {/* Clear filters pill */}
            {(searchQuery || typeFilter !== "all" || statusFilter !== "all" || sortBy !== "newest") && (
              <div className="flex items-center justify-between text-xs border-t border-border/40 pt-2.5">
                <span className="text-muted-foreground">
                  Showing {filteredAndSortedDocs.length} of {documents.length} documents matching filters.
                </span>
                <button
                  onClick={() => {
                    setSearchQuery("");
                    setTypeFilter("all");
                    setStatusFilter("all");
                    setSortBy("newest");
                  }}
                  className="text-xs font-semibold text-primary hover:underline cursor-pointer"
                >
                  Reset all filters
                </button>
              </div>
            )}
          </div>

          {/* List display pane */}
          <div className="rounded-2xl border border-border bg-card p-6 shadow-sm">
            <DocumentList
              documents={filteredAndSortedDocs}
              isLoading={isLoading}
              error={error}
              onDelete={handleDelete}
              onRename={renameDocument}
              onRefresh={() => fetchDocuments()}
              selectedIds={selectedDocId ? [selectedDocId] : []}
              onSelect={(id) => setSelectedDocId((prev) => (prev === id ? null : id))}
              viewMode={viewMode}
            />
          </div>
        </motion.div>
      </div>

      {/* Slide-out details pane */}
      <AnimatePresence>
        {selectedDocId && (
          <DocumentSummaryPane
            document={selectedDocument}
            onClose={() => setSelectedDocId(null)}
          />
        )}
      </AnimatePresence>
    </div>
  );
}
