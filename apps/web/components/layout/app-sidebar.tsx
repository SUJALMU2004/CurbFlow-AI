"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import {
  BarChart3,
  ChevronsLeft,
  ChevronsRight,
  DatabaseZap,
  FileText,
  Map,
  Radar,
  Route,
  ShieldCheck,
  Sparkles,
  Target
} from "lucide-react";

import { cn } from "@/lib/utils";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: BarChart3 },
  { href: "/map", label: "Map Intelligence", icon: Map },
  { href: "/hotspots", label: "Hotspots", icon: Target },
  { href: "/hidden-bottlenecks", label: "Hidden Bottlenecks", icon: Radar },
  { href: "/predictions", label: "Predictions", icon: Sparkles },
  { href: "/planner", label: "Enforcement Planner", icon: Route },
  { href: "/reports", label: "Evaluation Report", icon: FileText },
  { href: "/data-quality", label: "Data Quality", icon: ShieldCheck }
];

const sidebarStorageKey = "curbflow-sidebar-collapsed";

export function AppSidebar() {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    const stored = window.localStorage.getItem(sidebarStorageKey);
    if (stored) {
      setCollapsed(stored === "true");
    }
  }, []);

  function toggleCollapsed() {
    setCollapsed((current) => {
      const next = !current;
      window.localStorage.setItem(sidebarStorageKey, String(next));
      return next;
    });
  }

  return (
    <aside
      className={cn(
        "border-b bg-white/95 shadow-sm backdrop-blur lg:sticky lg:top-0 lg:flex lg:h-screen lg:flex-col lg:border-b-0 lg:border-r lg:shadow-none lg:transition-[width] lg:duration-300 lg:ease-in-out",
        collapsed ? "lg:w-[5.25rem]" : "lg:w-[19rem]"
      )}
    >
      <div
        className={cn(
          "relative flex items-center gap-3 px-4 py-4 lg:px-4 lg:py-5",
          collapsed && "lg:justify-center lg:px-3"
        )}
      >
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-primary text-primary-foreground shadow-sm">
          <DatabaseZap className="h-5 w-5" />
        </div>
        <div className={cn("min-w-0 transition-opacity duration-200", collapsed && "lg:hidden")}>
          <p className="truncate text-base font-semibold">CurbFlow AI</p>
          <p className="truncate text-xs text-muted-foreground">Predict. Prioritize. Decongest.</p>
        </div>
        <button
          type="button"
          onClick={toggleCollapsed}
          aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          title={collapsed ? "Expand sidebar" : "Collapse sidebar"}
          className={cn(
            "ml-auto hidden h-9 w-9 shrink-0 items-center justify-center rounded-md border bg-white text-muted-foreground shadow-sm transition-colors hover:bg-accent hover:text-accent-foreground focus:outline-none focus:ring-2 focus:ring-ring focus:ring-offset-2 lg:inline-flex",
            collapsed && "lg:absolute lg:left-[3.75rem] lg:top-5 lg:z-20"
          )}
        >
          {collapsed ? <ChevronsRight className="h-4 w-4" /> : <ChevronsLeft className="h-4 w-4" />}
        </button>
      </div>

      <nav
        aria-label="Primary navigation"
        className={cn(
          "flex gap-2 overflow-x-auto px-3 pb-3 lg:flex-1 lg:flex-col lg:overflow-visible lg:px-4 lg:pb-4",
          collapsed && "lg:items-center lg:px-3"
        )}
      >
        {navItems.map((item) => {
          const Icon = item.icon;
          const active = pathname === item.href || pathname.startsWith(`${item.href}/`);

          return (
            <Link
              key={item.href}
              href={item.href}
              title={collapsed ? item.label : undefined}
              aria-label={collapsed ? item.label : undefined}
              className={cn(
                "group relative inline-flex min-h-10 shrink-0 items-center gap-2 rounded-md px-3 text-sm font-medium text-muted-foreground transition-colors hover:bg-accent hover:text-accent-foreground lg:w-full",
                active && "bg-primary text-primary-foreground shadow-sm hover:bg-primary hover:text-primary-foreground",
                collapsed && "lg:h-11 lg:w-11 lg:justify-center lg:px-0"
              )}
            >
              <Icon className="h-4 w-4 shrink-0" />
              <span className={cn("whitespace-nowrap", collapsed && "lg:hidden")}>{item.label}</span>
              {collapsed ? (
                <span className="pointer-events-none absolute left-[3.25rem] z-30 hidden whitespace-nowrap rounded-md border bg-popover px-2 py-1 text-xs font-medium text-popover-foreground opacity-0 shadow-md transition-opacity group-hover:opacity-100 lg:block">
                  {item.label}
                </span>
              ) : null}
            </Link>
          );
        })}
      </nav>

      <div className={cn("hidden border-t px-4 py-4 lg:block", collapsed && "lg:px-3")}>
        <div
          className={cn(
            "rounded-lg border bg-secondary/60 p-3",
            collapsed && "flex h-11 items-center justify-center p-0"
          )}
          title="Phase 6 Ready"
        >
          {collapsed ? (
            <Sparkles className="h-4 w-4 text-primary" />
          ) : (
            <>
              <p className="text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">Phase 6 Ready</p>
              <p className="mt-1 text-sm font-medium">Evaluation reporting</p>
            </>
          )}
        </div>
      </div>
    </aside>
  );
}
