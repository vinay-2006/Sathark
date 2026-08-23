import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import {
  Activity,
  CheckCircle2,
  Clock,
  MapPin,
  Search,
  ShieldCheck,
  AlertCircle,
  FileText,
} from "lucide-react";

import { PriorityBadge, StatusBadge } from "@/components/common/Badges";
import { GlassCard, SectionHeading } from "@/components/common/GlassCard";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useApp } from "@/lib/app-state";
import { formatDateTime, relativeTime } from "@/lib/format";
import * as api from "@/lib/api";
import type { Complaint } from "@/lib/types";

export const Route = createFileRoute("/app/track")({
  component: Page,
});

const STEPS = [
  { key: "SUBMITTED", label: "Submitted", statuses: ["NEW", "submitted", "received"] },
  { key: "UNDER_REVIEW", label: "Under Review", statuses: ["UNDER_REVIEW", "under_review", "processing", "analysed", "triaged"] },
  { key: "IN_PROGRESS", label: "Assigned / In Progress", statuses: ["ASSIGNED", "IN_PROGRESS", "assigned", "in_progress"] },
  { key: "RESOLVED", label: "Resolved", statuses: ["RESOLVED", "CLOSED", "resolved", "rejected"] },
];

export function Page() {
  const { visibleComplaints, refetchData } = useApp();
  const [selectedId, setSelectedId] = useState<string>("");
  const [timelineEvents, setTimelineEvents] = useState<any[]>([]);
  const [loadingTimeline, setLoadingTimeline] = useState(false);

  useEffect(() => {
    refetchData();
  }, [refetchData]);

  const complaint = visibleComplaints.find((c) => c.id === selectedId) || visibleComplaints[0];

  useEffect(() => {
    if (complaint && !selectedId) {
      setSelectedId(complaint.id);
    }
  }, [complaint, selectedId]);

  useEffect(() => {
    if (!complaint?.id) return;
    setLoadingTimeline(true);
    fetch(`${api.API_BASE}/timeline/${complaint.id}`, {
      headers: {
        Authorization: `Bearer ${localStorage.getItem("sathark.session") ? JSON.parse(localStorage.getItem("sathark.session")!).token : ""}`,
      },
    })
      .then((res) => (res.ok ? res.json() : null))
      .then((json) => {
        if (json?.data?.events) {
          setTimelineEvents(json.data.events);
        } else {
          setTimelineEvents(complaint.timeline || []);
        }
      })
      .catch(() => setTimelineEvents(complaint.timeline || []))
      .finally(() => setLoadingTimeline(false));
  }, [complaint?.id]);

  if (!visibleComplaints.length) {
    return (
      <div className="space-y-6">
        <SectionHeading
          eyebrow="Live case tracking"
          title="Track complaint"
          description="Follow the real-time lifecycle and SLA milestones of your submitted grievances."
        />
        <GlassCard className="p-8 text-center">
          <FileText className="mx-auto h-10 w-10 text-muted-foreground/50" />
          <h3 className="mt-3 text-base font-semibold">No complaints found</h3>
          <p className="mt-1 text-sm text-muted-foreground">Register a complaint to view live progress tracking.</p>
        </GlassCard>
      </div>
    );
  }

  const currentStatusNorm = (complaint?.status || "NEW").toUpperCase();
  const getStepIndex = (status: string) => {
    const s = status.toUpperCase();
    if (["RESOLVED", "CLOSED", "REJECTED"].includes(s)) return 3;
    if (["ASSIGNED", "IN_PROGRESS"].includes(s)) return 2;
    if (["UNDER_REVIEW", "PROCESSING", "TRIAGED"].includes(s)) return 1;
    return 0;
  };

  const activeStepIdx = getStepIndex(currentStatusNorm);

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="Live case tracking"
        title="Track complaint"
        description="Follow the real-time lifecycle and SLA milestones of your submitted grievances."
      />

      {/* Select Complaint Selector */}
      <GlassCard className="flex flex-wrap items-center justify-between gap-4">
        <div className="flex items-center gap-2">
          <Search className="h-4 w-4 text-primary" />
          <span className="text-sm font-semibold">Select Complaint:</span>
        </div>
        <Select value={selectedId} onValueChange={setSelectedId}>
          <SelectTrigger className="w-full sm:w-[380px]">
            <SelectValue placeholder="Choose a complaint to track" />
          </SelectTrigger>
          <SelectContent>
            {visibleComplaints.map((c) => (
              <SelectItem key={c.id} value={c.id}>
                {c.reference} · {c.title.slice(0, 32)} ({c.category})
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </GlassCard>

      {complaint ? (
        <div className="grid gap-4 xl:grid-cols-3">
          <div className="space-y-4 xl:col-span-2">
            {/* Status Progression Stepper */}
            <GlassCard>
              <p className="text-sm font-semibold">Status Progression</p>
              <div className="mt-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                {STEPS.map((step, idx) => {
                  const isCompleted = idx <= activeStepIdx;
                  const isCurrent = idx === activeStepIdx;
                  return (
                    <div key={step.key} className="flex flex-1 items-center gap-3 sm:flex-col sm:items-center sm:text-center">
                      <div
                        className={`grid h-9 w-9 shrink-0 place-items-center rounded-full text-xs font-bold transition-colors ${
                          isCompleted
                            ? "bg-primary text-primary-foreground shadow-md shadow-primary/20"
                            : "bg-muted text-muted-foreground border border-border"
                        } ${isCurrent ? "ring-4 ring-primary/20" : ""}`}
                      >
                        {isCompleted ? <CheckCircle2 className="h-5 w-5" /> : idx + 1}
                      </div>
                      <div className="min-w-0">
                        <p className={`text-xs font-semibold ${isCurrent ? "text-primary" : "text-foreground/80"}`}>
                          {step.label}
                        </p>
                        <p className="text-[10px] text-muted-foreground">
                          {isCurrent ? "Current Status" : isCompleted ? "Completed" : "Pending"}
                        </p>
                      </div>
                    </div>
                  );
                })}
              </div>
            </GlassCard>

            {/* Complaint Meta & Location */}
            <GlassCard className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-xs text-muted-foreground">{complaint.reference}</span>
                <div className="flex items-center gap-2">
                  <PriorityBadge priority={complaint.priority} />
                  <StatusBadge status={complaint.status} />
                </div>
              </div>
              <h3 className="text-base font-semibold">{complaint.title}</h3>
              <p className="text-sm leading-relaxed text-muted-foreground">{complaint.description}</p>
              <div className="flex flex-wrap items-center gap-4 pt-2 text-xs text-muted-foreground border-t border-border/50">
                <span className="flex items-center gap-1">
                  <MapPin className="h-3.5 w-3.5 text-primary" />
                  {complaint.address || complaint.ward}
                </span>
                <span className="flex items-center gap-1">
                  <Clock className="h-3.5 w-3.5" />
                  Submitted {relativeTime(complaint.createdAt)}
                </span>
              </div>
            </GlassCard>

            {/* Real Timeline Events */}
            <GlassCard>
              <div className="flex items-center justify-between">
                <p className="text-sm font-semibold">Real-Time Audit Timeline</p>
                {loadingTimeline ? <span className="text-xs text-muted-foreground animate-pulse">Syncing timeline…</span> : null}
              </div>
              {timelineEvents.length ? (
                <ol className="mt-4 space-y-4">
                  {[...timelineEvents].reverse().map((t, idx) => (
                    <li key={t.id || idx} className="relative pl-6">
                      <span className="absolute left-0 top-1.5 h-2.5 w-2.5 rounded-full bg-primary ring-4 ring-primary/15" />
                      <span className="absolute left-[4.5px] top-5 h-[calc(100%_-_4px)] w-px bg-border" />
                      <div className="flex flex-wrap items-baseline justify-between gap-2">
                        <p className="text-sm font-semibold">{t.title || t.event || "Status Event"}</p>
                        <span className="text-[11px] text-muted-foreground">{formatDateTime(t.created_at || t.timestamp || t.at || new Date().toISOString())}</span>
                      </div>
                      <p className="mt-0.5 text-xs text-muted-foreground">{t.note || (typeof t.detail === "string" ? t.detail : JSON.stringify(t.detail || {}))}</p>
                      {t.actor || t.performed_by ? <p className="mt-0.5 text-[10px] text-muted-foreground">Actor: {t.actor || t.performed_by}</p> : null}
                    </li>
                  ))}
                </ol>
              ) : (
                <p className="mt-4 text-xs text-muted-foreground">Initial registration event logged. Further events appear as officers update status.</p>
              )}
            </GlassCard>
          </div>

          <div className="space-y-4">
            {/* AI Triage & Incident Overview */}
            <GlassCard>
              <div className="flex items-center gap-2">
                <Activity className="h-4 w-4 text-primary" />
                <p className="text-sm font-semibold">AI Triage Overview</p>
              </div>
              <div className="mt-3 space-y-2 text-xs">
                <div className="flex justify-between py-1 border-b border-border/40">
                  <span className="text-muted-foreground">Category:</span>
                  <span className="font-semibold">{complaint.category}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-border/40">
                  <span className="text-muted-foreground">Priority Level:</span>
                  <span className="font-semibold">{complaint.priority}</span>
                </div>
                <div className="flex justify-between py-1 border-b border-border/40">
                  <span className="text-muted-foreground">AI Confidence:</span>
                  <span className="font-mono">{Math.round((complaint.aiCategoryConfidence || 0.9) * 100)}%</span>
                </div>
              </div>
            </GlassCard>

            {complaint.duplicateOf || complaint.incident_id ? (
              <GlassCard className="border-warning/30 bg-warning/5">
                <div className="flex items-center gap-2 text-warning">
                  <ShieldCheck className="h-4 w-4" />
                  <p className="text-sm font-semibold">Linked Incident Cluster</p>
                </div>
                <p className="mt-2 text-xs text-muted-foreground">
                  This complaint has been grouped into municipal incident cluster <span className="font-mono text-foreground font-semibold">{complaint.duplicateOf || complaint.incident_id}</span> for priority resolution.
                </p>
              </GlassCard>
            ) : null}
          </div>
        </div>
      ) : null}
    </div>
  );
}
