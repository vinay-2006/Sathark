import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import { Bell, Check, CheckCheck, Filter, Inbox, ShieldAlert, Sparkles } from "lucide-react";
import { toast } from "sonner";

import { GlassCard, SectionHeading } from "@/components/common/GlassCard";
import { Button } from "@/components/ui/button";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import * as api from "@/lib/api";
import { useApp } from "@/lib/app-state";
import { formatDateTime, relativeTime } from "@/lib/format";
import type { Notification } from "@/lib/types";

export const Route = createFileRoute("/app/notifications")({
  component: Page,
});

export function Page() {
  const { user, myNotifications, refetchData } = useApp();
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState<"all" | "unread" | "read">("all");
  const [actionLoading, setActionLoading] = useState(false);

  const loadNotifications = async () => {
    setLoading(true);
    try {
      await refetchData();
      const list = await api.listNotifications();
      setNotifications(list);
    } catch (err) {
      console.warn("Failed to load notifications:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadNotifications();
  }, [user?.id]);

  const filteredNotifications = useMemo(() => {
    return notifications.filter((n) => {
      if (filter === "unread") return !n.read;
      if (filter === "read") return n.read;
      return true;
    });
  }, [notifications, filter]);

  const unreadCount = useMemo(() => notifications.filter((n) => !n.read).length, [notifications]);

  const handleMarkRead = async (id: string) => {
    try {
      await api.markNotificationRead(id);
      setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read: true } : n)));
      toast.success("Notification marked as read");
      refetchData();
    } catch (err: any) {
      toast.error("Failed to mark notification as read.");
    }
  };

  const handleMarkAllRead = async () => {
    setActionLoading(true);
    try {
      await api.markAllNotificationsRead();
      setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
      toast.success("All notifications marked as read");
      refetchData();
    } catch (err: any) {
      toast.error("Failed to mark all as read.");
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="Real-Time Alerts"
        title="Notifications Center"
        description="System updates, complaint progress milestones, and departmental resolution alerts for your account."
        actions={
          unreadCount > 0 ? (
            <Button
              variant="outline"
              size="sm"
              onClick={handleMarkAllRead}
              disabled={actionLoading}
              className="gap-1.5 text-xs border-primary/30 text-primary hover:bg-primary/10"
            >
              <CheckCheck className="h-4 w-4" /> Mark all as read ({unreadCount})
            </Button>
          ) : null
        }
      />

      {/* Tabs & Controls */}
      <GlassCard className="flex flex-wrap items-center justify-between gap-4">
        <Tabs value={filter} onValueChange={(v: any) => setFilter(v)} className="w-full sm:w-auto">
          <TabsList className="grid w-full grid-cols-3 sm:w-auto">
            <TabsTrigger value="all" className="text-xs">
              All ({notifications.length})
            </TabsTrigger>
            <TabsTrigger value="unread" className="text-xs">
              Unread ({unreadCount})
            </TabsTrigger>
            <TabsTrigger value="read" className="text-xs">
              Read ({notifications.length - unreadCount})
            </TabsTrigger>
          </TabsList>
        </Tabs>
      </GlassCard>

      {/* Notification List */}
      <div className="space-y-3">
        {loading ? (
          <GlassCard className="p-8 text-center text-xs text-muted-foreground">
            Fetching notification records from database…
          </GlassCard>
        ) : filteredNotifications.length === 0 ? (
          <GlassCard className="p-12 text-center">
            <Inbox className="mx-auto h-10 w-10 text-muted-foreground/40" />
            <h3 className="mt-3 text-base font-semibold">No notifications found</h3>
            <p className="mt-1 text-xs text-muted-foreground">
              {filter === "unread" ? "You have read all your notifications!" : "No notifications available for your account."}
            </p>
          </GlassCard>
        ) : (
          filteredNotifications.map((n) => (
            <div
              key={n.id}
              className={`rounded-2xl border p-4 transition-all ${
                !n.read
                  ? "border-primary/50 bg-primary/[0.06] shadow-sm shadow-primary/5"
                  : "border-border/60 bg-card/60"
              }`}
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-start gap-3">
                  <div className={`mt-0.5 grid h-8 w-8 shrink-0 place-items-center rounded-xl ${!n.read ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground"}`}>
                    <Bell className="h-4 w-4" />
                  </div>
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <h4 className="text-sm font-semibold text-foreground">{n.title}</h4>
                      {!n.read ? (
                        <span className="h-2 w-2 rounded-full bg-primary ring-4 ring-primary/20" />
                      ) : null}
                    </div>
                    <p className="text-xs text-muted-foreground leading-relaxed">{n.body}</p>
                    <p className="text-[11px] text-muted-foreground/80 pt-1">
                      {formatDateTime(n.at)} ({relativeTime(n.at)})
                    </p>
                  </div>
                </div>

                {!n.read ? (
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleMarkRead(n.id)}
                    className="h-8 gap-1 text-xs text-primary hover:bg-primary/10 shrink-0"
                  >
                    <Check className="h-3.5 w-3.5" /> Mark read
                  </Button>
                ) : (
                  <span className="text-[11px] text-muted-foreground shrink-0 font-mono">Read</span>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
