import { Link, useRouterState } from "@tanstack/react-router";
import { ChevronsLeft, ChevronsRight } from "lucide-react";

import { BrandLock, LogoMark } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import { useApp } from "@/lib/app-state";
import { NAV_GROUPS, ROLE_LABEL } from "@/lib/nav";
import { cn } from "@/lib/utils";

export function AppSidebar({
  collapsed,
  onToggle,
  onNavigate,
}: {
  collapsed: boolean;
  onToggle: () => void;
  onNavigate?: () => void;
}) {
  const { user } = useApp();
  const pathname = useRouterState({ select: (s) => s.location.pathname });
  if (!user) return null;

  return (
    <aside
      className={cn(
        "flex h-full flex-col border-r border-sidebar-border bg-sidebar backdrop-blur-2xl transition-[width] duration-300",
        collapsed ? "w-[76px]" : "w-[268px]",
      )}
    >
      <div className={cn("flex items-center gap-2 px-4 py-5", collapsed && "justify-center px-2")}>
        {collapsed ? (
          <Link to="/app/dashboard">
            <LogoMark size="md" />
          </Link>
        ) : (
          <BrandLock to="/app/dashboard" size="sm" />
        )}
      </div>

      <ScrollArea className="flex-1 px-3">
        <nav className="space-y-5 pb-4">
          {NAV_GROUPS.map((group) => {
            const items = group.items.filter((i) => i.roles.includes(user.role));
            if (items.length === 0) return null;
            return (
              <div key={group.label}>
                {!collapsed ? (
                  <p className="px-2 pb-2 text-[10px] font-semibold uppercase tracking-[0.16em] text-muted-foreground">
                    {group.label}
                  </p>
                ) : null}
                <ul className="space-y-1">
                  {items.map((item) => {
                    const active = pathname === item.to || pathname.startsWith(`${item.to}/`);
                    return (
                      <li key={item.to}>
                        <Link
                          to={item.to}
                          onClick={onNavigate}
                          title={item.label}
                          className={cn(
                            "group flex items-center gap-3 rounded-xl px-2.5 py-2 text-sm font-medium transition-all",
                            collapsed && "justify-center px-0",
                            active
                              ? "bg-sidebar-accent text-sidebar-accent-foreground shadow-sm"
                              : "text-sidebar-foreground/75 hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground",
                            item.emergency && !active && "text-emergency hover:bg-emergency/10 hover:text-emergency",
                          )}
                        >
                          <item.icon className={cn("h-4.5 w-4.5 shrink-0", active && "text-sidebar-primary")} />
                          {!collapsed ? <span className="truncate">{item.label}</span> : null}
                        </Link>
                      </li>
                    );
                  })}
                </ul>
              </div>
            );
          })}
        </nav>
      </ScrollArea>

      <div className="border-t border-sidebar-border p-3">
        {!collapsed ? (
          <div className="mb-2 rounded-xl bg-sidebar-accent/50 p-3">
            <p className="truncate text-xs font-semibold">{user.name}</p>
            <p className="truncate text-[11px] text-muted-foreground">{ROLE_LABEL[user.role]}</p>
          </div>
        ) : null}
        <Button variant="ghost" size="sm" onClick={onToggle} className="w-full justify-center gap-2 text-xs">
          {collapsed ? <ChevronsRight className="h-4 w-4" /> : <ChevronsLeft className="h-4 w-4" />}
          {!collapsed ? "Collapse" : null}
        </Button>
      </div>
    </aside>
  );
}
