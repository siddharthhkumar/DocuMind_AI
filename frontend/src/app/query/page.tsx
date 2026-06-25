"use client";

import { useState, useEffect } from "react";
import { motion, AnimatePresence, Variants } from "framer-motion";
import ChatInterface from "@/components/query/ChatInterface";
import Sidebar from "@/components/layout/Sidebar";
import ChatHistorySidebar from "@/components/query/ChatHistorySidebar";
import { useDocuments } from "@/hooks/useDocuments";
import { useChatHistory } from "@/hooks/useChatHistory";
import { FileText, Filter, X } from "lucide-react";
import { cn } from "@/lib/utils";

const pageVariants: Variants = {
  hidden: { opacity: 0 },
  visible: {
    opacity: 1,
    transition: { duration: 0.3 },
  },
};

export default function QueryPage() {
  const { documents } = useDocuments();
  const {
    activeThread,
    groupedThreads,
    activeThreadId,
    createNewThread,
    deleteThread,
    renameThread,
    updateActiveThreadMessages,
    updateActiveThreadDocs,
    setActiveThreadId,
  } = useChatHistory();

  const [selectedIds, setSelectedIds] = useState<string[]>([]);
  const [showFilter, setShowFilter] = useState(false);
  const [historyOpen, setHistoryOpen] = useState(false);

  const readyDocs = documents.filter((d) => d.status === "ready");

  // Load thread-specific document scoping when thread changes
  useEffect(() => {
    if (activeThread) {
      setSelectedIds(activeThread.selectedDocumentIds || []);
    }
  }, [activeThreadId, activeThread]);

  const toggleDoc = (id: string) => {
    const next = selectedIds.includes(id)
      ? selectedIds.filter((x) => x !== id)
      : [...selectedIds, id];
    
    setSelectedIds(next);
    updateActiveThreadDocs(next);
  };

  const clearFilter = () => {
    setSelectedIds([]);
    updateActiveThreadDocs([]);
  };

  return (
    <div className="flex min-h-[calc(100vh-4rem)]">
      {/* Dashboard navigation sidebar */}
      <Sidebar />

      {/* Main Container */}
      <motion.div
        className="relative flex h-[calc(100vh-4rem)] flex-1 flex-row lg:pl-60 bg-background overflow-hidden"
        initial="hidden"
        animate="visible"
        variants={pageVariants}
      >
        {/* Ambient Glow background */}
        <div className="pointer-events-none absolute inset-0 -z-10 overflow-hidden">
          <div className="absolute top-0 right-1/4 h-80 w-80 rounded-full bg-indigo-500/5 blur-[100px]" />
          <div className="absolute -top-10 left-10 h-72 w-72 rounded-full bg-purple-500/5 blur-[90px]" />
        </div>

        {/* Chat History Sidebar panel */}
        <ChatHistorySidebar
          groupedThreads={groupedThreads}
          activeThreadId={activeThreadId}
          onSelectThread={setActiveThreadId}
          onNewChat={() => createNewThread("New Chat", [])}
          onDeleteThread={deleteThread}
          onRenameThread={renameThread}
          isOpen={historyOpen}
          onClose={() => setHistoryOpen(false)}
        />

        {/* Chat Content Panel */}
        <div className="flex-1 flex flex-col h-full overflow-hidden border-l border-border/40">
          {/* Header */}
          <div className="flex-shrink-0 border-b border-border px-6 py-4 bg-card/40 backdrop-blur-md">
            <div className="flex items-center justify-between">
              <div>
                <h1 className="text-xl font-bold text-foreground">Ask AI</h1>
                <p className="text-xs text-muted-foreground">
                  {selectedIds.length > 0
                    ? `Scoped to ${selectedIds.length} document${selectedIds.length > 1 ? "s" : ""}`
                    : "Searching all documents"}
                </p>
              </div>

              {/* Document filter controls */}
              <div className="flex items-center gap-3">
                {selectedIds.length > 0 && (
                  <button
                    onClick={clearFilter}
                    className="flex items-center gap-1.5 rounded-lg border border-destructive/20 bg-destructive/10 px-3 py-1.5 text-xs text-destructive hover:bg-destructive/20 transition-colors cursor-pointer"
                  >
                    <X className="h-3 w-3" />
                    Clear filter
                  </button>
                )}
                {readyDocs.length > 0 && (
                  <button
                    onClick={() => setShowFilter(!showFilter)}
                    className={cn(
                      "flex items-center gap-2 rounded-xl border px-3 py-2 text-xs font-medium transition-all cursor-pointer",
                      showFilter
                        ? "border-primary/40 bg-primary/10 text-primary"
                        : "border-border bg-card text-muted-foreground hover:text-foreground hover:bg-accent"
                    )}
                  >
                    <Filter className="h-3.5 w-3.5" />
                    Filter docs
                    {selectedIds.length > 0 && (
                      <span className="ml-1.5 rounded-full bg-primary px-1.5 py-0.5 text-[10px] text-primary-foreground">
                        {selectedIds.length}
                      </span>
                    )}
                  </button>
                )}
              </div>
            </div>

            {/* Document filter panel */}
            <AnimatePresence>
              {showFilter && readyDocs.length > 0 && (
                <motion.div
                  initial={{ height: 0, opacity: 0 }}
                  animate={{ height: "auto", opacity: 1 }}
                  exit={{ height: 0, opacity: 0 }}
                  transition={{ duration: 0.2 }}
                  className="mt-4 flex flex-wrap gap-2 overflow-hidden"
                >
                  {readyDocs.map((doc) => (
                    <button
                      key={doc.id}
                      onClick={() => toggleDoc(doc.id)}
                      className={cn(
                        "flex items-center gap-2 rounded-xl border px-3 py-1.5 text-xs font-medium transition-all cursor-pointer",
                        selectedIds.includes(doc.id)
                          ? "border-primary/50 bg-primary/20 text-primary"
                          : "border-border bg-card text-muted-foreground hover:text-foreground hover:border-muted-foreground/30"
                      )}
                    >
                      <FileText className="h-3 w-3" />
                      {doc.title || doc.original_filename}
                    </button>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>
          </div>

          {/* Chat interface panel */}
          <div className="flex-1 overflow-hidden">
            <ChatInterface
              selectedDocumentIds={selectedIds}
              activeThread={activeThread}
              updateActiveThreadMessages={updateActiveThreadMessages}
              renameActiveThread={renameThread}
              onToggleSidebar={() => setHistoryOpen(!historyOpen)}
            />
          </div>
        </div>
      </motion.div>
    </div>
  );
}
