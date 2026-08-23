import { Link, createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import {
  Activity,
  AlarmClock,
  BarChart3,
  CheckCircle2,
  ClipboardList,
  Gauge,
  ShieldAlert,
  Siren,
  Timer,
  TrendingUp,
  Users,
} from "lucide-react";

import { AiSummaryCard } from "@/components/ai/AiPanels";
import { PriorityBadge, StatusBadge } from "@/components/common/Badges";
import { GlassCard, SectionHeading } from "@/components/common/GlassCard";
import { StatCard } from "@/components/common/StatCard";
import { CategoryBarChart, DonutChart, GaugeChart, TrendAreaChart } from "@/components/charts/Charts";
import { Button } from "@/components/ui/button";
import { Progress } from "@/components/ui/progress";
import { departmentPerformance, kpis, monthlyTrend } from "@/lib/analytics";
import { useApp } from "@/lib/app-state";
import { relativeTime } from "@/lib/format";
import { ROLE_LABEL } from "@/lib/nav";
import * as api from "@/lib/api";

export const Route = createFileRoute("/app/dashboard")({
  component: Page,
});

function Page() {
  const { user, visibleComplaints, departments, users, myNotifications, refetchData } = useApp();
  const [dashboardSummary, setDashboardSummary] = useState<any>(null);

  useEffect(() => {
    refetchData();
  }, [refetchData]);

  useEffect(() => {
    api.getDashboard().then((summary) => {
      if (summary) {
        setDashboardSummary(summary);
      }
    });
  }, [visibleComplaints]);

  if (!user) return null;

  const stats = kpis(visibleComplaints);
  const trend = monthlyTrend(visibleComplaints);
  const recent = [...visibleComplaints]
    .sort((a, b) => new Date(b.updatedAt).getTime() - new Date(a.updatedAt).getTime())
    .slice(0, 6);
  const emergencies = visibleComplaints.filter((c) => c.isEmergency && !["RESOLVED", "CLOSED"].includes(c.status)).slice(0, 4);
  const spotlight = recent[0];

  // Extract DB values from DashboardSummary
  const dbTotalComplaints = dashboardSummary?.total_complaints ?? stats.total;
  const dbTotalIncidents = dashboardSummary?.total_incidents ?? 0;

  // Complaints status aggregates from DB
  const compStatusMap = (dashboardSummary?.complaints_by_status || []).reduce(
    (acc: any, item: any) => ({ ...acc, [item.status.toLowerCase()]: item.count }),
    {}
  );
  const dbOpenCount =
    compStatusMap["submitted"] || compStatusMap["new"] || compStatusMap["under_review"] || compStatusMap["in_progress"] || compStatusMap["assigned"]
      ? (compStatusMap["submitted"] || 0) +
        (compStatusMap["new"] || 0) +
        (compStatusMap["under_review"] || 0) +
        (compStatusMap["in_progress"] || 0) +
        (compStatusMap["assigned"] || 0)
      : stats.open;

  const dbResolvedCount =
    compStatusMap["resolved"] !== undefined || compStatusMap["closed"] !== undefined
      ? (compStatusMap["resolved"] || 0) + (compStatusMap["closed"] || 0)
      : stats.resolved;

  // Status donut data from DB
  const statusDonutData =
    dashboardSummary?.complaints_by_status && dashboardSummary.complaints_by_status.length > 0
      ? dashboardSummary.complaints_by_status.map((item: any) => ({
          label: item.status.replace(/_/g, " ").toUpperCase(),
          value: item.count,
        }))
      : [
          { label: "Submitted", value: stats.open },
          { label: "Resolved", value: stats.resolved },
        ];

  // Category bar chart data from DB
  const categoryBarData =
    dashboardSummary?.complaints_by_category && dashboardSummary.complaints_by_category.length > 0
      ? dashboardSummary.complaints_by_category.map((item: any) => ({
          label: item.category,
          value: item.count,
        }))
      : [
          { label: "Roads", value: 4 },
          { label: "Garbage", value: 3 },
          { label: "Flood", value: 3 },
        ];

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow={`${ROLE_LABEL[user.role]} workspace`}
        title={`Good to see you, ${user.name.split(" ")[0]}`}
        description={
          user.role === "citizen"
            ? "Your complaints, live status and emergency channel in one place."
            : user.role === "officer"
              ? "Your assigned queue, SLA clocks and ward-level workload for today."
              : "City-wide grievance posture, department performance and emergency load."
        }
        actions={
          <>
            {user.role !== "officer" ? (
              <Button asChild className="gap-2">
                <Link to="/app/complaints/new">
                  <ClipboardList className="h-4 w-4" /> New complaint
                </Link>
              </Button>
            ) : null}
            <Button asChild variant="outline" className="gap-2 border-emergency/40 text-emergency hover:bg-emergency/10 hover:text-emergency">
              <Link to="/app/sos">
                <ShieldAlert className="h-4 w-4" /> SOS
              </Link>
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <StatCard
          index={0}
          label={user.role === "citizen" ? "My complaints" : "Total complaints"}
          value={dbTotalComplaints}
          icon={ClipboardList}
          delta={8}
          sub="DB aggregate count"
        />
        <StatCard index={1} label="Open cases" value={dbOpenCount} icon={Activity} tone="warning" sub={`${stats.slaBreached} past SLA window`} />
        <StatCard index={2} label="Resolved cases" value={dbResolvedCount} icon={CheckCircle2} tone="success" delta={12} sub="DB resolved count" />
        <StatCard index={3} label="Active Incidents" value={dbTotalIncidents} icon={Siren} tone="emergency" sub={`${stats.critical} critical priority`} />
      </div>

      <div className="grid gap-4 xl:grid-cols-3">
        <GlassCard className="xl:col-span-2">
          <SectionHeading
            eyebrow="12-month view"
            title="Registered vs resolved"
            description="Monthly grievance intake against closures and emergency escalations."
          />
          <div className="mt-4">
            <TrendAreaChart
              data={trend}
              keys={[
                { key: "registered", label: "Registered" },
                { key: "resolved", label: "Resolved" },
                { key: "emergency", label: "Emergency" },
              ]}
            />
          </div>
        </GlassCard>

        <GlassCard>
          <p className="text-sm font-semibold">SLA compliance</p>
          <p className="mt-1 text-xs text-muted-foreground">Cases closed within departmental SLA window.</p>
          <GaugeChart value={Math.max(0, 100 - Math.round((stats.slaBreached / Math.max(1, dbTotalComplaints)) * 100))} label="within SLA" />
          <div className="mt-2 space-y-3 text-sm">
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-muted-foreground">
                <Timer className="h-4 w-4" /> Avg. closure
              </span>
              <span className="font-semibold">{stats.avgResolutionHours}h</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-muted-foreground">
                <AlarmClock className="h-4 w-4" /> Breached
              </span>
              <span className="font-semibold text-emergency">{stats.slaBreached}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="flex items-center gap-2 text-muted-foreground">
                <Users className="h-4 w-4" /> Unread alerts
              </span>
              <span className="font-semibold">{myNotifications.filter((n) => !n.read).length}</span>
            </div>
          </div>
        </GlassCard>
      </div>

      <div className="grid gap-4 xl:grid-cols-3">
        <GlassCard className="xl:col-span-2">
          <SectionHeading
            eyebrow="Live queue"
            title="Recently updated cases"
            actions={
              <Button asChild variant="ghost" size="sm">
                <Link to={user.role === "citizen" ? "/app/complaints" : "/app/incidents"}>View all</Link>
              </Button>
            }
          />
          <div className="mt-4 space-y-2">
            {recent.map((c) => (
              <Link
                key={c.id}
                to="/app/complaints/$id"
                params={{ id: c.id }}
                className="flex flex-wrap items-center gap-3 rounded-2xl border border-border bg-card/60 p-3 transition-colors hover:border-primary/40 hover:bg-primary/5"
              >
                <span className="font-mono text-xs text-muted-foreground">{c.reference}</span>
                <span className="min-w-0 flex-1 truncate text-sm font-medium">{c.title}</span>
                <PriorityBadge priority={c.priority} />
                <StatusBadge status={c.status} />
                <span className="text-xs text-muted-foreground">{relativeTime(c.updatedAt)}</span>
              </Link>
            ))}
            {recent.length === 0 ? (
              <p className="rounded-2xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
                Nothing here yet. Register your first complaint to get started.
              </p>
            ) : null}
          </div>
        </GlassCard>

        <GlassCard className="border-emergency/25">
          <div className="flex items-center gap-2 text-emergency">
            <Siren className="h-4 w-4 animate-pulse" />
            <p className="text-sm font-semibold">Active emergencies</p>
          </div>
          <div className="mt-4 space-y-2">
            {emergencies.map((c) => (
              <Link
                key={c.id}
                to="/app/complaints/$id"
                params={{ id: c.id }}
                className="block rounded-2xl border border-emergency/25 bg-emergency/[0.06] p-3"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-xs font-semibold uppercase tracking-wide text-emergency">{c.emergencyType}</span>
                  <span className="text-[11px] text-muted-foreground">{relativeTime(c.createdAt)}</span>
                </div>
                <p className="mt-1 truncate text-sm font-medium">{c.title}</p>
                <p className="mt-0.5 truncate text-xs text-muted-foreground">{c.address}</p>
              </Link>
            ))}
            {emergencies.length === 0 ? (
              <p className="rounded-2xl border border-dashed border-border p-6 text-center text-sm text-muted-foreground">
                No active emergency incidents in your scope.
              </p>
            ) : null}
          </div>
        </GlassCard>
      </div>

      {spotlight ? (
        <div className="grid gap-4 xl:grid-cols-3">
          <AiSummaryCard complaint={spotlight} className="xl:col-span-2" />
          <GlassCard>
            <p className="text-sm font-semibold">Status distribution (DB)</p>
            <DonutChart data={statusDonutData} height={230} />
          </GlassCard>
        </div>
      ) : null}

      {user.role !== "citizen" ? (
        <div className="grid gap-4 xl:grid-cols-2">
          <GlassCard>
            <SectionHeading eyebrow="Load" title="Cases by category (DB)" />
            <div className="mt-4">
              <CategoryBarChart data={categoryBarData.slice(0, 8)} vertical height={300} />
            </div>
          </GlassCard>
          <GlassCard>
            <SectionHeading
              eyebrow="Departments"
              title="Resolution scorecard"
              actions={
                <Button asChild variant="ghost" size="sm" className="gap-1.5">
                  <Link to="/app/analytics">
                    <BarChart3 className="h-4 w-4" /> Analytics
                  </Link>
                </Button>
              }
            />
            <div className="mt-4 space-y-3.5">
              {departmentPerformance(visibleComplaints, departments)
                .sort((a, b) => b.total - a.total)
                .slice(0, 6)
                .map((d) => (
                  <div key={d.id}>
                    <div className="flex items-baseline justify-between gap-3">
                      <p className="truncate text-sm font-medium">{d.name}</p>
                      <span className="font-mono text-xs text-muted-foreground">
                        {d.resolved}/{d.total} · {d.rate}%
                      </span>
                    </div>
                    <Progress value={d.rate} className="mt-1.5 h-1.5" />
                  </div>
                ))}
            </div>
          </GlassCard>
        </div>
      ) : null}

      {user.role === "admin" ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
          <StatCard index={0} label="Registered users" value={users.filter((u) => u.role === "citizen").length} icon={Users} tone="muted" />
          <StatCard index={1} label="Field officers" value={users.filter((u) => u.role === "officer").length} icon={Gauge} tone="primary" />
          <StatCard index={2} label="Departments" value={departments.length} icon={BarChart3} tone="muted" />
          <StatCard index={3} label="Citizen upvotes" value={visibleComplaints.reduce((s, c) => s + c.upvotes, 0)} icon={TrendingUp} tone="success" />
        </div>
      ) : null}
    </div>
  );
}