"use client";

import { useEffect, useRef, useState } from "react";
import { Send, StopCircle, Trash2, Sparkles, ChevronDown, History, ArrowDown } from "lucide-react";
import { useQuery } from "@/hooks/useQuery";
import MessageBubble from "./MessageBubble";
import { cn } from "@/lib/utils";
import type { ChatThread } from "@/hooks/useChatHistory";
import type { ChatMessage } from "@/types";

interface ChatInterfaceProps {
  selectedDocumentIds?: string[];
  activeThread: ChatThread | null;
  updateActiveThreadMessages: (messages: ChatMessage[]) => void;
  renameActiveThread: (id: string, title: string) => void;
  onToggleSidebar: () => void;
}

const EXAMPLE_QUESTIONS = [
  "What are the main topics covered?",
  "Summarize the key findings",
  "What are the conclusions?",
  "List any recommendations mentioned",
];

const FOLLOW_UP_QUESTIONS = [
  "Summarize the sources used above",
  "Elaborate on the key arguments",
  "Are there any limitations mentioned?",
];

export default function ChatInterface({
  selectedDocumentIds = [],
  activeThread,
  updateActiveThreadMessages,
  renameActiveThread,
  onToggleSidebar,
}: ChatInterfaceProps) {
  const { messages, setMessages, queryState, sendMessage, clearMessages, cancelStream } = useQuery();
  const [input, setInput] = useState("");
  const [autoScroll, setAutoScroll] = useState(true);

  const bottomRef = useRef<HTMLDivElement>(null);
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const scrollContainerRef = useRef<HTMLDivElement>(null);
  const prevActiveThreadIdRef = useRef<string | null>(null);

  // Sync messages when active thread changes
  useEffect(() => {
    if (activeThread && activeThread.id !== prevActiveThreadIdRef.current) {
      setMessages(activeThread.messages);
      prevActiveThreadIdRef.current = activeThread.id;
      setAutoScroll(true);
    }
  }, [activeThread, setMessages]);

  // Sync messages back to parent thread history and auto-rename thread
  useEffect(() => {
    if (activeThread && messages.length > 0) {
      updateActiveThreadMessages(messages);

      // Auto-rename thread title if it's "New Chat"
      if (activeThread.title === "New Chat" && messages[0].role === "user") {
        const firstQuestion = messages[0].content;
        const newTitle =
          firstQuestion.length > 25
            ? firstQuestion.slice(0, 22) + "..."
            : firstQuestion;
        renameActiveThread(activeThread.id, newTitle);
      }
    }
  }, [messages, activeThread, updateActiveThreadMessages, renameActiveThread]);

  // Smart Auto-scroll: scroll to bottom on new messages only if autoScroll is enabled
  useEffect(() => {
    if (autoScroll && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: "smooth" });
    }
  }, [messages, autoScroll]);

  // Monitor scroll behavior to enable/disable autoScroll
  const handleScroll = () => {
    const container = scrollContainerRef.current;
    if (!container) return;

    const threshold = 120; // px threshold from bottom
    const isAtBottom =
      container.scrollHeight - container.scrollTop - container.clientHeight <= threshold;

    setAutoScroll(isAtBottom);
  };

  // Auto-resize textarea height
  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = "auto";
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 160)}px`;
    }
  }, [input]);

  const handleSubmit = async (e?: React.FormEvent, overrideText?: string) => {
    e?.preventDefault();
    const q = (overrideText || input).trim();
    if (!q || queryState.isLoading) return;

    setInput("");
    setAutoScroll(true);

    // Call API helper
    await sendMessage(q, selectedDocumentIds);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  const handleClear = () => {
    clearMessages();
    if (activeThread) {
      updateActiveThreadMessages([]);
    }
  };

  // Determine if we should show suggested follow-up questions
  const lastMessage = messages[messages.length - 1];
  const showFollowUps =
    lastMessage &&
    lastMessage.role === "assistant" &&
    !lastMessage.isStreaming &&
    !queryState.isLoading;

  return (
    <div className="relative flex h-full flex-col bg-background">
      {/* Smart Scroll-to-Bottom Button */}
      {!autoScroll && messages.length > 0 && (
        <button
          onClick={() => {
            setAutoScroll(true);
            bottomRef.current?.scrollIntoView({ behavior: "smooth" });
          }}
          className="absolute bottom-28 left-1/2 z-30 -translate-x-1/2 flex items-center gap-1.5 rounded-full border border-primary/20 bg-primary/90 px-4 py-2.5 text-xs font-semibold text-primary-foreground shadow-lg hover:bg-primary backdrop-blur-sm transition-all cursor-pointer hover:scale-105 active:scale-95 duration-200"
        >
          <ArrowDown className="h-3.5 w-3.5 animate-bounce" />
          New messages below
        </button>
      )}

      {/* Messages Scroll Area */}
      <div
        ref={scrollContainerRef}
        onScroll={handleScroll}
        className="flex-1 overflow-y-auto px-4 py-6 space-y-6 scrollbar-thin scrollbar-thumb-border"
      >
        {messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full min-h-[300px] gap-6 px-4">
            {/* Header toggle for mobile */}
            <button
              onClick={onToggleSidebar}
              className="lg:hidden mb-4 flex items-center gap-1.5 rounded-xl border border-border bg-card px-3 py-1.5 text-xs text-muted-foreground hover:text-foreground cursor-pointer"
            >
              <History className="h-4.5 w-4.5" />
              Show History
            </button>

            {/* Icon */}
            <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-gradient-to-br from-indigo-600/20 to-purple-600/20 border border-indigo-500/20 shadow-sm">
              <Sparkles className="h-8 w-8 text-indigo-500 dark:text-indigo-400" />
            </div>

            <div className="text-center">
              <h3 className="text-lg font-semibold text-foreground">Ask me anything</h3>
              <p className="mt-1 text-sm text-muted-foreground max-w-sm">
                {selectedDocumentIds.length > 0
                  ? `Searching ${selectedDocumentIds.length} selected document${selectedDocumentIds.length > 1 ? "s" : ""}`
                  : "Questions are answered from all your documents"}
              </p>
            </div>

            {/* Example suggested questions */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 w-full max-w-md">
              {EXAMPLE_QUESTIONS.map((q) => (
                <button
                  key={q}
                  onClick={() => {
                    setInput(q);
                    textareaRef.current?.focus();
                  }}
                  className="rounded-xl border border-border bg-card/50 px-4 py-3 text-left text-xs text-muted-foreground transition-all hover:border-primary/50 hover:bg-accent hover:text-foreground cursor-pointer"
                >
                  "{q}"
                </button>
              ))}
            </div>
          </div>
        ) : (
          <div className="mx-auto max-w-3xl space-y-6">
            {messages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
            <div ref={bottomRef} className="h-2" />
          </div>
        )}
      </div>

      {/* Input Area */}
      <div className="border-t border-border bg-card/60 px-4 py-4 backdrop-blur-md">
        <div className="mx-auto max-w-3xl">
          {/* Suggested Follow-up Questions */}
          {showFollowUps && (
            <div className="mb-4 flex flex-wrap gap-2 animate-in fade-in slide-in-from-bottom-2 duration-300">
              {FOLLOW_UP_QUESTIONS.map((q) => (
                <button
                  key={q}
                  onClick={(e) => handleSubmit(e, q)}
                  className="rounded-full border border-border bg-background/50 hover:bg-accent px-3 py-1.5 text-xs text-muted-foreground hover:text-foreground transition-all cursor-pointer shadow-sm active:scale-95"
                >
                  {q}
                </button>
              ))}
            </div>
          )}

          {/* Error Message */}
          {queryState.error && (
            <div className="mb-3 rounded-xl border border-destructive/20 bg-destructive/10 px-3 py-2 text-xs text-destructive">
              {queryState.error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="flex flex-col gap-3">
            <div className={cn(
              "relative flex items-end gap-2 rounded-2xl border bg-card px-4 py-3 transition-all",
              queryState.isLoading
                ? "border-primary/45 shadow-sm shadow-primary/10"
                : "border-border focus-within:border-primary/50 focus-within:ring-1 focus-within:ring-primary/20"
            )}>
              {/* History Toggle */}
              <button
                type="button"
                onClick={onToggleSidebar}
                className="rounded-lg p-1.5 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors cursor-pointer mr-1"
                title="Toggle chat history"
              >
                <History className="h-4.5 w-4.5" />
              </button>

              <textarea
                ref={textareaRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask a question about your documents..."
                className="flex-1 resize-none bg-transparent text-sm text-foreground placeholder:text-muted-foreground focus:outline-none min-h-[24px] max-h-[160px]"
                rows={1}
                disabled={queryState.isLoading}
              />

              <div className="flex items-center gap-2 flex-shrink-0">
                {messages.length > 0 && (
                  <button
                    type="button"
                    onClick={handleClear}
                    className="rounded-lg p-1.5 text-muted-foreground hover:text-foreground hover:bg-accent transition-colors cursor-pointer"
                    title="Clear chat"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                )}

                {queryState.isStreaming ? (
                  <button
                    type="button"
                    onClick={cancelStream}
                    className="flex h-8 w-8 items-center justify-center rounded-xl bg-destructive/15 text-destructive hover:bg-destructive/25 transition-colors cursor-pointer animate-pulse"
                    title="Stop generating"
                  >
                    <StopCircle className="h-4 w-4" />
                  </button>
                ) : (
                  <button
                    type="submit"
                    disabled={!input.trim() || queryState.isLoading}
                    className="flex h-8 w-8 items-center justify-center rounded-xl bg-primary text-primary-foreground shadow-sm hover:bg-primary/95 disabled:opacity-40 disabled:cursor-not-allowed cursor-pointer"
                  >
                    <Send className="h-3.5 w-3.5" />
                  </button>
                )}
              </div>
            </div>

            <p className="text-center text-[10px] text-muted-foreground">
              Answers are grounded in your uploaded documents · Powered by Gemini 2.5 Flash
            </p>
          </form>
        </div>
      </div>
    </div>
  );
}
