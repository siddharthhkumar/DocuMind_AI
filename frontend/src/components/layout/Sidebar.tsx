"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  LayoutDashboard,
  FileText,
  MessageSquare,
  Settings,
  HelpCircle,
  ChevronRight,
  Brain,
  Layers,
  BookOpen,
} from "lucide-react";
import { cn } from "@/lib/utils";

const mainNav = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, badge: null },
  { href: "/documents", label: "Documents", icon: FileText, badge: null },
  { href: "/query", label: "Ask AI", icon: MessageSquare, badge: null },
  { href: "/research", label: "Research Hub", icon: BookOpen, badge: "Beta" },
];

const bottomNav = [
  { href: "/settings", label: "Settings", icon: Settings },
  { href: "#", label: "Help", icon: HelpCircle },
];

export default function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="fixed left-0 top-16 bottom-0 z-40 hidden w-60 flex-col border-r border-border bg-card/60 backdrop-blur-md lg:flex">
      {/* Main nav */}
      <div className="flex-1 overflow-y-auto px-3 py-6 space-y-1">
        <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground/80">
          Navigation
        </p>
        {mainNav.map(({ href, label, icon: Icon, badge }) => {
          const isActive = pathname === href || pathname.startsWith(href);
          return (
            <Link
              key={href}
              href={href}
              className={cn(
                "group flex items-center justify-between rounded-xl px-3 py-2.5 text-sm font-medium transition-all duration-200",
                isActive
                  ? "bg-primary/10 text-primary border border-primary/20 shadow-sm"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground"
              )}
            >
              <div className="flex items-center gap-3">
                <div className={cn(
                  "flex h-7 w-7 items-center justify-center rounded-lg transition-colors",
                  isActive ? "bg-primary/20" : "group-hover:bg-accent"
                )}>
                  <Icon className={cn("h-4 w-4", isActive ? "text-primary" : "")} />
                </div>
                {label}
              </div>
              <div className="flex items-center gap-2">
                {badge && (
                  <span className="rounded-full bg-primary/10 px-2 py-0.5 text-[10px] font-semibold text-primary border border-primary/20">
                    {badge}
                  </span>
                )}
                {isActive && <ChevronRight className="h-3.5 w-3.5 text-primary" />}
              </div>
            </Link>
          );
        })}

        {/* Stats section */}
        <div className="mt-8">
          <p className="mb-3 px-3 text-[10px] font-semibold uppercase tracking-widest text-muted-foreground/80">
            System
          </p>
          <div className="rounded-xl border border-border bg-accent/40 p-4 space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Brain className="h-3.5 w-3.5 text-indigo-500" />
                <span className="text-xs text-muted-foreground">LLM Engine</span>
              </div>
              <span className="text-[10px] font-semibold text-indigo-600 dark:text-indigo-400">Gemini Flash</span>
            </div>
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Layers className="h-3.5 w-3.5 text-purple-500" />
                <span className="text-xs text-muted-foreground">Vector DB</span>
              </div>
              <span className="text-[10px] font-semibold text-purple-600 dark:text-purple-400">ChromaDB</span>
            </div>
            <div className="h-px bg-border" />
            <div className="flex items-center gap-1.5">
              <div className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
              <span className="text-[10px] text-muted-foreground">All systems operational</span>
            </div>
          </div>
        </div>
      </div>

      {/* Bottom nav */}
      <div className="border-t border-border px-3 py-4 space-y-1">
        {bottomNav.map(({ href, label, icon: Icon }) => {
          const isActive = pathname === href;
          return (
            <Link
              key={label}
              href={href}
              className={cn(
                "flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition-all",
                isActive
                  ? "bg-primary/10 text-primary"
                  : "text-muted-foreground hover:bg-accent hover:text-foreground"
              )}
            >
              <Icon className="h-4 w-4" />
              {label}
            </Link>
          );
        })}
      </div>
    </aside>
  );
}
