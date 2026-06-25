"use client";

import { useState, useEffect, useCallback, useMemo } from "react";
import type { ChatMessage } from "@/types";
import { generateId } from "@/lib/utils";

export interface ChatThread {
  id: string;
  title: string;
  messages: ChatMessage[];
  selectedDocumentIds: string[];
  created_at: string;
}

const LOCAL_STORAGE_THREADS_KEY = "documind_chat_threads";
const LOCAL_STORAGE_ACTIVE_ID_KEY = "documind_active_thread_id";

export function useChatHistory() {
  const [threads, setThreads] = useState<ChatThread[]>([]);
  const [activeThreadId, setActiveThreadId] = useState<string | null>(null);
  const [isLoaded, setIsLoaded] = useState(false);

  // Load from localStorage on mount
  useEffect(() => {
    if (typeof window === "undefined") return;

    try {
      const storedThreads = localStorage.getItem(LOCAL_STORAGE_THREADS_KEY);
      const storedActiveId = localStorage.getItem(LOCAL_STORAGE_ACTIVE_ID_KEY);

      let parsedThreads: ChatThread[] = [];
      if (storedThreads) {
        parsedThreads = JSON.parse(storedThreads);
      }

      if (parsedThreads.length === 0) {
        // Create initial default thread if empty
        const initialThread: ChatThread = {
          id: generateId(),
          title: "New Chat",
          messages: [],
          selectedDocumentIds: [],
          created_at: new Date().toISOString(),
        };
        parsedThreads = [initialThread];
        localStorage.setItem(LOCAL_STORAGE_THREADS_KEY, JSON.stringify(parsedThreads));
      }

      setThreads(parsedThreads);

      // Validate active thread ID
      if (storedActiveId && parsedThreads.some((t) => t.id === storedActiveId)) {
        setActiveThreadId(storedActiveId);
      } else {
        setActiveThreadId(parsedThreads[0].id);
        localStorage.setItem(LOCAL_STORAGE_ACTIVE_ID_KEY, parsedThreads[0].id);
      }
    } catch (e) {
      console.error("Failed to load chat history", e);
    } finally {
      setIsLoaded(true);
    }
  }, []);

  // Save to localStorage when threads or active ID changes
  const saveThreads = useCallback((newThreads: ChatThread[]) => {
    setThreads(newThreads);
    if (typeof window !== "undefined") {
      localStorage.setItem(LOCAL_STORAGE_THREADS_KEY, JSON.stringify(newThreads));
    }
  }, []);

  const saveActiveThreadId = useCallback((id: string | null) => {
    setActiveThreadId(id);
    if (typeof window !== "undefined" && id) {
      localStorage.setItem(LOCAL_STORAGE_ACTIVE_ID_KEY, id);
    }
  }, []);

  // Create new thread
  const createNewThread = useCallback((title = "New Chat", selectedDocumentIds: string[] = []) => {
    const newThread: ChatThread = {
      id: generateId(),
      title,
      messages: [],
      selectedDocumentIds,
      created_at: new Date().toISOString(),
    };

    const updatedThreads = [newThread, ...threads];
    saveThreads(updatedThreads);
    saveActiveThreadId(newThread.id);
    return newThread;
  }, [threads, saveThreads, saveActiveThreadId]);

  // Delete thread
  const deleteThread = useCallback((id: string) => {
    const updatedThreads = threads.filter((t) => t.id !== id);
    
    if (updatedThreads.length === 0) {
      // Always keep at least one thread
      const initialThread: ChatThread = {
        id: generateId(),
        title: "New Chat",
        messages: [],
        selectedDocumentIds: [],
        created_at: new Date().toISOString(),
      };
      saveThreads([initialThread]);
      saveActiveThreadId(initialThread.id);
    } else {
      saveThreads(updatedThreads);
      if (activeThreadId === id) {
        saveActiveThreadId(updatedThreads[0].id);
      }
    }
  }, [threads, activeThreadId, saveThreads, saveActiveThreadId]);

  // Rename thread
  const renameThread = useCallback((id: string, newTitle: string) => {
    if (!newTitle.trim()) return;
    const updatedThreads = threads.map((t) =>
      t.id === id ? { ...t, title: newTitle.trim() } : t
    );
    saveThreads(updatedThreads);
  }, [threads, saveThreads]);

  // Update messages in the active thread
  const updateActiveThreadMessages = useCallback((messages: ChatMessage[]) => {
    if (!activeThreadId) return;
    const updatedThreads = threads.map((t) =>
      t.id === activeThreadId ? { ...t, messages } : t
    );
    saveThreads(updatedThreads);
  }, [threads, activeThreadId, saveThreads]);

  // Update selected docs in the active thread
  const updateActiveThreadDocs = useCallback((selectedDocumentIds: string[]) => {
    if (!activeThreadId) return;
    const updatedThreads = threads.map((t) =>
      t.id === activeThreadId ? { ...t, selectedDocumentIds } : t
    );
    saveThreads(updatedThreads);
  }, [threads, activeThreadId, saveThreads]);

  // Active thread object helper
  const activeThread = useMemo(() => {
    return threads.find((t) => t.id === activeThreadId) || null;
  }, [threads, activeThreadId]);

  // Group threads by dates (Today, Yesterday, Last 7 days, Older)
  const groupedThreads = useMemo(() => {
    const groups: { [key: string]: ChatThread[] } = {
      Today: [],
      Yesterday: [],
      "Previous 7 Days": [],
      Older: [],
    };

    const now = new Date();
    const todayStart = new Date(now.getFullYear(), now.getMonth(), now.getDate()).getTime();
    const yesterdayStart = todayStart - 24 * 60 * 60 * 1000;
    const sevenDaysStart = todayStart - 7 * 24 * 60 * 60 * 1000;

    threads.forEach((thread) => {
      const threadDate = new Date(thread.created_at).getTime();
      if (threadDate >= todayStart) {
        groups["Today"].push(thread);
      } else if (threadDate >= yesterdayStart) {
        groups["Yesterday"].push(thread);
      } else if (threadDate >= sevenDaysStart) {
        groups["Previous 7 Days"].push(thread);
      } else {
        groups["Older"].push(thread);
      }
    });

    // Remove empty groups
    return Object.keys(groups).reduce((acc, key) => {
      if (groups[key].length > 0) {
        acc[key] = groups[key];
      }
      return acc;
    }, {} as { [key: string]: ChatThread[] });
  }, [threads]);

  return {
    threads,
    activeThreadId,
    activeThread,
    groupedThreads,
    isLoaded,
    createNewThread,
    deleteThread,
    renameThread,
    updateActiveThreadMessages,
    updateActiveThreadDocs,
    setActiveThreadId: saveActiveThreadId,
  };
}
