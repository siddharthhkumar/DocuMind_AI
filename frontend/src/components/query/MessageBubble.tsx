"use client";

import { cn } from "@/lib/utils";
import type { ChatMessage } from "@/types";
import { Brain, User, Loader2 } from "lucide-react";
import ReactMarkdown from "react-markdown";
import SourceCard from "./SourceCard";
import CodeBlock from "./CodeBlock";

interface MessageBubbleProps {
  message: ChatMessage;
}

export default function MessageBubble({ message }: MessageBubbleProps) {
  const isUser = message.role === "user";

  return (
    <div className={cn("flex gap-3 group", isUser ? "flex-row-reverse" : "flex-row")}>
      {/* Avatar */}
      <div className={cn(
        "flex-shrink-0 flex h-8 w-8 items-center justify-center rounded-xl border transition-colors",
        isUser
          ? "border-primary/25 bg-primary/10"
          : "border-purple-500/25 bg-purple-500/10"
      )}>
        {isUser ? (
          <User className="h-4 w-4 text-primary" />
        ) : (
          <Brain className="h-4 w-4 text-purple-500 dark:text-purple-400" />
        )}
      </div>

      <div className={cn("flex flex-col gap-2 max-w-[80%]", isUser ? "items-end" : "items-start")}>
        {/* Label */}
        <span className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
          {isUser ? "You" : "DocuMind AI"}
        </span>

        {/* Bubble */}
        <div className={cn(
          "relative rounded-2xl px-4 py-3 text-sm leading-relaxed shadow-sm transition-colors duration-300",
          isUser
            ? "bg-primary text-primary-foreground dark:bg-primary/20 dark:border dark:border-primary/30 dark:text-foreground"
            : "bg-card border border-border text-foreground"
        )}>
          {/* Pulsing Dots Typing Indicator */}
          {message.isStreaming && !message.content && (
            <div className="flex flex-col gap-1">
              <div className="flex items-center gap-1.5 text-[10px] font-bold tracking-wider uppercase text-purple-500/80 mb-0.5">
                <Loader2 className="h-3 w-3 animate-spin text-purple-500" />
                <span>Thinking...</span>
              </div>
              <div className="flex space-x-1.5 items-center py-2 px-1">
                <div className="h-2 w-2 bg-purple-500 rounded-full animate-bounce [animation-delay:-0.3s]"></div>
                <div className="h-2 w-2 bg-purple-500 rounded-full animate-bounce [animation-delay:-0.15s]"></div>
                <div className="h-2 w-2 bg-purple-500 rounded-full animate-bounce"></div>
              </div>
            </div>
          )}

          {/* Content */}
          {message.content && (
            <div className={cn(
              "prose prose-sm max-w-none break-words",
              isUser ? "prose-headings:text-primary-foreground dark:prose-headings:text-foreground" : "prose-headings:text-foreground prose-headings:font-semibold",
              "prose-code:text-primary dark:prose-code:text-purple-300 prose-code:bg-accent prose-code:rounded prose-code:px-1",
              "prose-pre:bg-transparent prose-pre:p-0 prose-pre:border-0",
              !isUser && "dark:prose-invert"
            )}>
              <ReactMarkdown
                components={{
                  code({ node, className, children, ...props }) {
                    const match = /language-(\w+)/.exec(className || "");
                    const isInline = !className;
                    
                    if (!isInline) {
                      return (
                        <CodeBlock
                          language={match ? match[1] : "text"}
                          code={String(children).replace(/\n$/, "")}
                        />
                      );
                    }
                    
                    return (
                      <code className={cn("rounded bg-accent/60 px-1.5 py-0.5 text-xs text-primary font-mono", className)} {...props}>
                        {children}
                      </code>
                    );
                  }
                }}
              >
                {message.content}
              </ReactMarkdown>
              {message.isStreaming && (
                <span className="ml-0.5 inline-block h-4 w-1.5 bg-purple-500 animate-pulse align-middle" />
              )}
            </div>
          )}
        </div>

        {/* Sources */}
        {!isUser && message.sources && message.sources.length > 0 && !message.isStreaming && (
          <div className="mt-1 w-full space-y-2">
            <p className="text-[10px] font-semibold uppercase tracking-widest text-muted-foreground">
              Sources ({message.sources.length})
            </p>
            <div className="grid gap-2 sm:grid-cols-2">
              {message.sources.slice(0, 4).map((source, i) => (
                <SourceCard key={i} source={source} index={i} />
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
