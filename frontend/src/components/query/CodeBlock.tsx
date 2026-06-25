"use client";

import { useState } from "react";
import { Check, Copy } from "lucide-react";
import { cn } from "@/lib/utils";

interface CodeBlockProps {
  language: string;
  code: string;
}

export default function CodeBlock({ language, code }: CodeBlockProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error("Failed to copy text", err);
    }
  };

  return (
    <div className="my-4 overflow-hidden rounded-xl border border-border bg-zinc-950 dark:bg-zinc-900/60 shadow-md">
      {/* Header bar */}
      <div className="flex items-center justify-between border-b border-border bg-zinc-900/80 px-4 py-2 text-xs font-mono text-zinc-400">
        <span className="capitalize">{language}</span>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1.5 rounded-lg border border-zinc-800 bg-zinc-900 px-2.5 py-1 text-[11px] hover:bg-zinc-800 hover:text-foreground active:scale-95 transition-all cursor-pointer"
          title="Copy code"
        >
          {copied ? (
            <>
              <Check className="h-3 w-3 text-emerald-400 animate-in fade-in zoom-in duration-200" />
              <span className="text-emerald-400">Copied!</span>
            </>
          ) : (
            <>
              <Copy className="h-3 w-3" />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>

      {/* Code wrapper */}
      <div className="overflow-x-auto p-4 font-mono text-xs text-zinc-100 leading-relaxed scrollbar-thin scrollbar-thumb-border">
        <pre className="!bg-transparent !p-0">
          <code className="block whitespace-pre">{code}</code>
        </pre>
      </div>
    </div>
  );
}
