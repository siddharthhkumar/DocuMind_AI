"use client";

import { useState } from "react";
import { Plus, MessageSquare, Trash2, Edit2, Check, X, Menu } from "lucide-react";
import { cn } from "@/lib/utils";
import type { ChatThread } from "@/hooks/useChatHistory";

interface ChatHistorySidebarProps {
  groupedThreads: { [key: string]: ChatThread[] };
  activeThreadId: string | null;
  onSelectThread: (id: string) => void;
  onNewChat: () => void;
  onDeleteThread: (id: string) => void;
  onRenameThread: (id: string, title: string) => void;
  isOpen: boolean;
  onClose: () => void;
}

export default function ChatHistorySidebar({
  groupedThreads,
  activeThreadId,
  onSelectThread,
  onNewChat,
  onDeleteThread,
  onRenameThread,
  isOpen,
  onClose,
}: ChatHistorySidebarProps) {
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");

  const startEditing = (thread: ChatThread, e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingId(thread.id);
    setEditTitle(thread.title);
  };

  const cancelEditing = (e: React.MouseEvent) => {
    e.stopPropagation();
    setEditingId(null);
    setEditTitle("");
  };

  const saveRename = (id: string, e: React.MouseEvent) => {
    e.stopPropagation();
    if (editTitle.trim()) {
      onRenameThread(id, editTitle.trim());
    }
    setEditingId(null);
    setEditTitle("");
  };

  const handleRenameKeyDown = (id: string, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      if (editTitle.trim()) {
        onRenameThread(id, editTitle.trim());
      }
      setEditingId(null);
      setEditTitle("");
    } else if (e.key === "Escape") {
      setEditingId(null);
      setEditTitle("");
    }
  };

  return (
    <>
      {/* Mobile Sidebar Overlay backdrop */}
      {isOpen && (
        <div
          className="fixed inset-0 z-40 bg-background/80 backdrop-blur-sm lg:hidden"
          onClick={onClose}
        />
      )}

      {/* Sidebar container */}
      <div
        className={cn(
          "fixed bottom-0 top-16 z-40 flex w-72 flex-col border-r border-border bg-card/60 backdrop-blur-md transition-transform duration-300 lg:static lg:w-64 lg:translate-x-0",
          isOpen ? "translate-x-0" : "-translate-x-full"
        )}
      >
        {/* New Chat Button */}
        <div className="p-4 border-b border-border">
          <button
            onClick={() => {
              onNewChat();
              onClose();
            }}
            className="flex w-full items-center justify-center gap-2 rounded-xl bg-primary px-4 py-2.5 text-sm font-semibold text-primary-foreground shadow-sm hover:bg-primary/95 hover:-translate-y-0.5 active:translate-y-0 transition-all cursor-pointer"
          >
            <Plus className="h-4 w-4" />
            New Chat
          </button>
        </div>

        {/* Chat List */}
        <div className="flex-1 overflow-y-auto p-3 space-y-4 scrollbar-thin scrollbar-thumb-border">
          {Object.keys(groupedThreads).length === 0 ? (
            <div className="flex flex-col items-center justify-center py-8 text-center">
              <MessageSquare className="h-6 w-6 text-muted-foreground/40 mb-2" />
              <p className="text-xs text-muted-foreground/60">No history yet</p>
            </div>
          ) : (
            Object.entries(groupedThreads).map(([group, threadsInGroup]) => (
              <div key={group} className="space-y-1">
                {/* Timeline Category Header */}
                <h4 className="px-3 text-[10px] font-semibold uppercase tracking-wider text-muted-foreground/80 py-1.5">
                  {group}
                </h4>
                {threadsInGroup.map((thread) => {
                  const isActive = thread.id === activeThreadId;
                  const isEditing = thread.id === editingId;

                  return (
                    <div
                      key={thread.id}
                      onClick={() => {
                        onSelectThread(thread.id);
                        onClose();
                      }}
                      className={cn(
                        "group relative flex items-center justify-between rounded-xl px-3 py-2.5 text-sm transition-all duration-200 cursor-pointer",
                        isActive
                          ? "bg-primary/10 text-primary border border-primary/10"
                          : "text-muted-foreground hover:bg-accent/50 hover:text-foreground"
                      )}
                    >
                      <div className="flex items-center gap-2.5 min-w-0 flex-1">
                        <MessageSquare className="h-4 w-4 flex-shrink-0 text-muted-foreground group-hover:text-foreground transition-colors" />

                        {isEditing ? (
                          <input
                            type="text"
                            value={editTitle}
                            onChange={(e) => setEditTitle(e.target.value)}
                            onKeyDown={(e) => handleRenameKeyDown(thread.id, e)}
                            onClick={(e) => e.stopPropagation()}
                            className="w-full bg-background border border-primary rounded px-2 py-0.5 text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-primary"
                            autoFocus
                          />
                        ) : (
                          <span className="truncate pr-4 font-medium">
                            {thread.title || "New Chat"}
                          </span>
                        )}
                      </div>

                      {/* Hover action icons */}
                      <div className="absolute right-2 flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-opacity duration-200 bg-gradient-to-l from-card pl-2">
                        {isEditing ? (
                          <>
                            <button
                              onClick={(e) => saveRename(thread.id, e)}
                              className="rounded p-1 hover:bg-primary/20 hover:text-primary transition-colors cursor-pointer"
                              title="Save Title"
                            >
                              <Check className="h-3 w-3" />
                            </button>
                            <button
                              onClick={cancelEditing}
                              className="rounded p-1 hover:bg-accent hover:text-muted-foreground transition-colors cursor-pointer"
                              title="Cancel"
                            >
                              <X className="h-3 w-3" />
                            </button>
                          </>
                        ) : (
                          <>
                            <button
                              onClick={(e) => startEditing(thread, e)}
                              className="rounded p-1 hover:bg-accent hover:text-primary transition-colors cursor-pointer"
                              title="Rename Chat"
                            >
                              <Edit2 className="h-3 w-3" />
                            </button>
                            <button
                              onClick={(e) => {
                                e.stopPropagation();
                                onDeleteThread(thread.id);
                              }}
                              className="rounded p-1 hover:bg-destructive/10 hover:text-destructive transition-colors cursor-pointer"
                              title="Delete Chat"
                            >
                              <Trash2 className="h-3 w-3" />
                            </button>
                          </>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            ))
          )}
        </div>
      </div>
    </>
  );
}
