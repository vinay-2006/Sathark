import { Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { Bell, Check, LogOut, Menu, Moon, Search, Settings, ShieldAlert, Sun, UserRound } from "lucide-react";

import { GlobalSearch } from "@/components/layout/GlobalSearch";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useApp } from "@/lib/app-state";
import { relativeTime, initials } from "@/lib/format";
import { ROLE_LABEL } from "@/lib/nav";
import { LANGUAGES, type LanguageCode } from "@/lib/types";

export function Topbar({ onOpenMobileNav }: { onOpenMobileNav: () => void }) {
  const { user, theme, setTheme, language, setLanguage, myNotifications, unreadCount, markAllRead, markNotification, signOut, switchDemoUser } =
    useApp();
  const navigate = useNavigate();
  const [searchOpen, setSearchOpen] = useState(false);
  if (!user) return null;

  return (
    <header className="sticky top-0 z-40 flex h-16 items-center gap-2 border-b border-border bg-background/70 px-3 backdrop-blur-2xl sm:px-5">
      <Button variant="ghost" size="icon" className="lg:hidden" onClick={onOpenMobileNav} aria-label="Open navigation">
        <Menu className="h-5 w-5" />
      </Button>

      <button
        onClick={() => setSearchOpen(true)}
        className="flex h-10 flex-1 items-center gap-2 rounded-xl border border-border bg-card/60 px-3 text-sm text-muted-foreground transition-colors hover:border-primary/40 sm:max-w-md"
      >
        <Search className="h-4 w-4" />
        <span className="truncate">Search complaints, incidents, people…</span>
        <kbd className="ml-auto hidden rounded-md border border-border px-1.5 py-0.5 text-[10px] sm:inline">⌘K</kbd>
      </button>

      <div className="ml-auto flex items-center gap-1.5">
        <Button asChild variant="destructive" size="sm" className="hidden gap-1.5 sm:inline-flex">
          <Link to="/app/sos">
            <ShieldAlert className="h-4 w-4" /> SOS
          </Link>
        </Button>

        <Select value={language} onValueChange={(v) => setLanguage(v as LanguageCode)}>
          <SelectTrigger className="hidden w-[104px] md:flex" aria-label="Language">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {LANGUAGES.map((l) => (
              <SelectItem key={l.code} value={l.code}>
                {l.native}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>

        {/* Demo User Switcher */}
        <Select value={user.role} onValueChange={(v) => switchDemoUser(v as Role)}>
          <SelectTrigger className="hidden h-9 w-[110px] sm:flex bg-primary/10 border-primary/20 text-xs font-semibold text-primary" aria-label="Demo Role Switcher">
            <SelectValue placeholder="Role" />
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="citizen">👤 Citizen</SelectItem>
            <SelectItem value="officer">👮 Officer</SelectItem>
            <SelectItem value="admin">🛡️ Admin</SelectItem>
          </SelectContent>
        </Select>

        <Button
          variant="ghost"
          size="icon"
          aria-label="Toggle theme"
          onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
        >
          {theme === "dark" ? <Sun className="h-4.5 w-4.5" /> : <Moon className="h-4.5 w-4.5" />}
        </Button>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <Button variant="ghost" size="icon" className="relative" aria-label="Notifications">
              <Bell className="h-4.5 w-4.5" />
              {unreadCount > 0 ? (
                <Badge className="absolute -right-0.5 -top-0.5 h-5 min-w-5 justify-center rounded-full bg-emergency px-1 text-[10px] text-emergency-foreground">
                  {unreadCount > 99 ? "99+" : unreadCount}
                </Badge>
              ) : null}
            </Button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-[340px]">
            <div className="flex items-center justify-between px-2 py-1.5">
              <DropdownMenuLabel className="p-0">Notifications</DropdownMenuLabel>
              <Button variant="ghost" size="sm" className="h-7 gap-1 text-xs" onClick={markAllRead}>
                <Check className="h-3.5 w-3.5" /> Mark all read
              </Button>
            </div>
            <DropdownMenuSeparator />
            <div className="max-h-80 overflow-y-auto">
              {myNotifications.slice(0, 8).map((n) => (
                <DropdownMenuItem
                  key={n.id}
                  className="flex-col items-start gap-1 py-2.5"
                  onClick={() => markNotification(n.id, true)}
                >
                  <div className="flex w-full items-center gap-2">
                    {!n.read ? <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-primary" /> : null}
                    <p className="truncate text-xs font-semibold">{n.title}</p>
                    <span className="ml-auto shrink-0 text-[10px] text-muted-foreground">{relativeTime(n.at)}</span>
                  </div>
                  <p className="line-clamp-2 text-[11px] text-muted-foreground">{n.body}</p>
                </DropdownMenuItem>
              ))}
            </div>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => navigate({ to: "/app/notifications" })}>
              Open notification centre
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>

        <DropdownMenu>
          <DropdownMenuTrigger asChild>
            <button className="flex items-center gap-2 rounded-xl px-1.5 py-1 transition-colors hover:bg-muted">
              <Avatar className="h-8 w-8 border border-border">
                <AvatarFallback className="bg-primary/10 text-xs font-semibold text-primary">
                  {initials(user.name)}
                </AvatarFallback>
              </Avatar>
              <span className="hidden text-left leading-tight sm:block">
                <span className="block max-w-[130px] truncate text-xs font-semibold">{user.name}</span>
                <span className="block text-[10px] text-muted-foreground">{ROLE_LABEL[user.role]}</span>
              </span>
            </button>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="end" className="w-56">
            <DropdownMenuLabel className="text-xs font-normal text-muted-foreground">{user.email}</DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem onClick={() => navigate({ to: "/app/profile" })}>
              <UserRound className="h-4 w-4" /> Profile
            </DropdownMenuItem>
            <DropdownMenuItem onClick={() => navigate({ to: "/app/settings" })}>
              <Settings className="h-4 w-4" /> Settings
            </DropdownMenuItem>
            <DropdownMenuSeparator />
            <DropdownMenuItem
              className="text-destructive"
              onClick={() => {
                signOut();
                navigate({ to: "/login", replace: true });
              }}
            >
              <LogOut className="h-4 w-4" /> Sign out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      <GlobalSearch open={searchOpen} onOpenChange={setSearchOpen} />
    </header>
  );
}
