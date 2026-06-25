"use client";

import { useCallback, useRef, useState } from "react";
import { queryApi } from "@/lib/api";
import type { ChatMessage, QueryState, SourceChunk, StreamChunk } from "@/types";
import { generateId } from "@/lib/utils";

interface UseQueryReturn {
  messages: ChatMessage[];
  setMessages: React.Dispatch<React.SetStateAction<ChatMessage[]>>;
  queryState: QueryState;
  sendMessage: (
    question: string,
    documentIds?: string[]
  ) => Promise<void>;
  clearMessages: () => void;
  cancelStream: () => void;
}

export function useQuery(): UseQueryReturn {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [queryState, setQueryState] = useState<QueryState>({
    isLoading: false,
    isStreaming: false,
    error: null,
  });
  const abortRef = useRef<AbortController | null>(null);

  const sendMessage = useCallback(
    async (question: string, documentIds: string[] = []) => {
      if (!question.trim()) return;

      // Cancel any previous stream
      abortRef.current?.abort();
      abortRef.current = new AbortController();

      // Add user message
      const userMessage: ChatMessage = {
        id: generateId(),
        role: "user",
        content: question,
        timestamp: new Date(),
      };

      // Placeholder AI message (streaming)
      const assistantId = generateId();
      const assistantMessage: ChatMessage = {
        id: assistantId,
        role: "assistant",
        content: "",
        sources: [],
        timestamp: new Date(),
        isStreaming: true,
      };

      setMessages((prev) => [...prev, userMessage, assistantMessage]);
      setQueryState({ isLoading: true, isStreaming: true, error: null });

      let accumulatedContent = "";
      let sources: SourceChunk[] = [];

      try {
        const stream = queryApi.queryStream(
          {
            question,
            document_ids: documentIds,
            stream: true,
            top_k: 5,
          },
          abortRef.current.signal
        );

        for await (const rawChunk of stream) {
          try {
            const chunk: StreamChunk = JSON.parse(rawChunk);

            if (chunk.type === "token" && chunk.content) {
              accumulatedContent += chunk.content;
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantId
                    ? { ...m, content: accumulatedContent }
                    : m
                )
              );
            } else if (chunk.type === "sources" && chunk.sources) {
              sources = chunk.sources;
              setMessages((prev) =>
                prev.map((m) =>
                  m.id === assistantId ? { ...m, sources } : m
                )
              );
            } else if (chunk.type === "done") {
              break;
            } else if (chunk.type === "error") {
              throw new Error(chunk.error || "Stream error");
            }
          } catch {
            // Skip malformed chunks
          }
        }

        // Finalize message
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? { ...m, isStreaming: false, content: accumulatedContent, sources }
              : m
          )
        );
        setQueryState({ isLoading: false, isStreaming: false, error: null });
      } catch (err) {
        if ((err as Error).name === "AbortError") return;

        const errMsg = err instanceof Error ? err.message : "Query failed";
        setMessages((prev) =>
          prev.map((m) =>
            m.id === assistantId
              ? {
                  ...m,
                  isStreaming: false,
                  content: accumulatedContent || `⚠️ Error: ${errMsg}`,
                }
              : m
          )
        );
        setQueryState({ isLoading: false, isStreaming: false, error: errMsg });
      }
    },
    []
  );

  const clearMessages = useCallback(() => {
    abortRef.current?.abort();
    setMessages([]);
    setQueryState({ isLoading: false, isStreaming: false, error: null });
  }, []);

  const cancelStream = useCallback(() => {
    abortRef.current?.abort();
    setMessages((prev) =>
      prev.map((m) => (m.isStreaming ? { ...m, isStreaming: false } : m))
    );
    setQueryState((prev) => ({ ...prev, isLoading: false, isStreaming: false }));
  }, []);

  return { messages, setMessages, queryState, sendMessage, clearMessages, cancelStream };
}
