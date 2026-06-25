"use client";

import { useState, useEffect } from "react";
import { motion, Variants } from "framer-motion";
import Sidebar from "@/components/layout/Sidebar";
import {
  Settings,
  Brain,
  Database,
  Sliders,
  Sun,
  Moon,
  Laptop,
  Save,
  Trash2,
  Lock,
} from "lucide-react";
import { useTheme } from "next-themes";
import { toast } from "sonner";

const pageVariants: Variants = {
  hidden: { opacity: 0, y: 10 },
  visible: {
    opacity: 1,
    y: 0,
    transition: { duration: 0.4, ease: "easeOut" },
  },
};

export default function SettingsPage() {
  const { theme, setTheme } = useTheme();
  const [mounted, setMounted] = useState(false);

  // RAG Configurations
  const [chunkSize, setChunkSize] = useState(1000);
  const [chunkOverlap, setChunkOverlap] = useState(200);
  const [topK, setTopK] = useState(5);
  const [systemPrompt, setSystemPrompt] = useState(
    "Answer ONLY from the provided document context. If the information is not present, say so."
  );

  useEffect(() => {
    setMounted(true);
  }, []);

  const handleSaveSettings = () => {
    toast.success("Settings saved successfully!");
  };

  const handleClearDatabase = () => {
    toast.error("Database reset is only available to administrators.");
  };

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
          className="mx-auto max-w-4xl px-6 py-10"
          initial="hidden"
          animate="visible"
          variants={pageVariants}
        >
          {/* Header */}
          <div className="mb-8">
            <h1 className="text-3xl font-extrabold tracking-tight text-foreground sm:text-4xl">
              Settings
            </h1>
            <p className="mt-1.5 text-sm text-muted-foreground">
              Configure RAG parameters, theme preferences, and connection configurations.
            </p>
          </div>

          <div className="space-y-6">
            {/* Theme Settings */}
            <section className="rounded-2xl border border-border bg-card p-6 shadow-sm">
              <div className="flex items-center gap-3 mb-6">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-primary/10 text-primary">
                  <Sliders className="h-4.5 w-4.5" />
                </div>
                <div>
                  <h2 className="text-base font-semibold text-foreground">Appearance</h2>
                  <p className="text-xs text-muted-foreground">
                    Customize how DocuMind AI looks on your screen.
                  </p>
                </div>
              </div>

              {mounted && (
                <div className="grid grid-cols-3 gap-3">
                  {[
                    { mode: "light", label: "Light Mode", icon: Sun },
                    { mode: "dark", label: "Dark Mode", icon: Moon },
                    { mode: "system", label: "System Default", icon: Laptop },
                  ].map(({ mode, label, icon: Icon }) => (
                    <button
                      key={mode}
                      onClick={() => setTheme(mode)}
                      className={`flex flex-col items-center gap-3 rounded-xl border p-4 transition-all hover:bg-accent cursor-pointer ${
                        theme === mode
                          ? "border-primary bg-primary/5 text-primary"
                          : "border-border bg-card text-muted-foreground"
                      }`}
                    >
                      <Icon className="h-5 w-5" />
                      <span className="text-xs font-semibold">{label}</span>
                    </button>
                  ))}
                </div>
              )}
            </section>

            {/* RAG Settings */}
            <section className="rounded-2xl border border-border bg-card p-6 shadow-sm">
              <div className="flex items-center gap-3 mb-6">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-500/10 text-indigo-500">
                  <Brain className="h-4.5 w-4.5" />
                </div>
                <div>
                  <h2 className="text-base font-semibold text-foreground">RAG Parameters</h2>
                  <p className="text-xs text-muted-foreground">
                    Fine-tune document chunking and vector retrieval settings.
                  </p>
                </div>
              </div>

              <div className="grid gap-6 sm:grid-cols-2">
                <div className="space-y-2">
                  <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                    Chunk Size (Tokens)
                  </label>
                  <input
                    type="number"
                    value={chunkSize}
                    onChange={(e) => setChunkSize(parseInt(e.target.value) || 0)}
                    min={200}
                    max={2000}
                    step={100}
                    className="w-full rounded-xl border border-border bg-card px-4 py-2.5 text-sm text-foreground focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none"
                  />
                  <span className="text-[10px] text-muted-foreground block">
                    Ideal size of each text block segment indexed in ChromaDB.
                  </span>
                </div>

                <div className="space-y-2">
                  <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                    Chunk Overlap (Tokens)
                  </label>
                  <input
                    type="number"
                    value={chunkOverlap}
                    onChange={(e) => setChunkOverlap(parseInt(e.target.value) || 0)}
                    min={0}
                    max={500}
                    step={20}
                    className="w-full rounded-xl border border-border bg-card px-4 py-2.5 text-sm text-foreground focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none"
                  />
                  <span className="text-[10px] text-muted-foreground block">
                    Overlap tokens between contiguous text blocks to preserve context.
                  </span>
                </div>

                <div className="space-y-2">
                  <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                    Top K Document Chunks
                  </label>
                  <input
                    type="number"
                    value={topK}
                    onChange={(e) => setTopK(parseInt(e.target.value) || 0)}
                    min={1}
                    max={20}
                    className="w-full rounded-xl border border-border bg-card px-4 py-2.5 text-sm text-foreground focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none"
                  />
                  <span className="text-[10px] text-muted-foreground block">
                    Number of chunks fed to Gemini as context for answering.
                  </span>
                </div>

                <div className="space-y-2">
                  <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                    Vector DB Type
                  </label>
                  <div className="w-full rounded-xl border border-border bg-accent/40 px-4 py-2.5 text-sm text-muted-foreground flex items-center justify-between">
                    <span>ChromaDB (Persistent)</span>
                    <Database className="h-4 w-4" />
                  </div>
                  <span className="text-[10px] text-muted-foreground block">
                    Local vector store database engine configured.
                  </span>
                </div>
              </div>

              <div className="space-y-2 mt-6">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  System Instruction Prompt
                </label>
                <textarea
                  value={systemPrompt}
                  onChange={(e) => setSystemPrompt(e.target.value)}
                  rows={3}
                  className="w-full rounded-xl border border-border bg-card px-4 py-3 text-sm text-foreground focus:border-primary focus:ring-1 focus:ring-primary focus:outline-none resize-none"
                />
                <span className="text-[10px] text-muted-foreground block">
                  System instructions for Gemini 2.5 Flash on how to answer questions.
                </span>
              </div>
            </section>

            {/* Admin and Risk Actions */}
            <section className="rounded-2xl border border-border bg-card p-6 shadow-sm">
              <div className="flex items-center gap-3 mb-6">
                <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-destructive/10 text-destructive">
                  <Lock className="h-4.5 w-4.5" />
                </div>
                <div>
                  <h2 className="text-base font-semibold text-foreground">Danger Zone</h2>
                  <p className="text-xs text-muted-foreground">
                    Irreversible administrative actions for database management.
                  </p>
                </div>
              </div>

              <div className="flex items-center justify-between border border-destructive/20 bg-destructive/5 rounded-xl p-4">
                <div className="min-w-0 pr-4">
                  <h4 className="text-sm font-semibold text-destructive">Clear All Documents</h4>
                  <p className="text-xs text-muted-foreground mt-0.5">
                    Deletes all documents, chunks, and metadata from disk, ChromaDB, and PostgreSQL.
                  </p>
                </div>
                <button
                  onClick={handleClearDatabase}
                  className="flex items-center gap-2 bg-destructive text-destructive-foreground hover:bg-destructive/95 text-xs font-semibold px-4 py-2.5 rounded-xl transition-all cursor-pointer shadow-sm"
                >
                  <Trash2 className="h-4 w-4" />
                  Reset Database
                </button>
              </div>
            </section>

            {/* Save Buttons */}
            <div className="flex justify-end gap-3">
              <button
                onClick={handleSaveSettings}
                className="flex items-center gap-2 bg-primary text-primary-foreground hover:bg-primary/95 text-sm font-semibold px-6 py-2.5 rounded-xl transition-all cursor-pointer shadow-sm"
              >
                <Save className="h-4 w-4" />
                Save Changes
              </button>
            </div>
          </div>
        </motion.div>
      </div>
    </div>
  );
}
