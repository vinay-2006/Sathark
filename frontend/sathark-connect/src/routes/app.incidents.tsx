import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertCircle,
  Building2,
  CheckCircle2,
  Clock,
  Filter,
  Layers,
  MapPin,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
} from "lucide-react";
import { toast } from "sonner";

import { PriorityBadge, StatusBadge } from "@/components/common/Badges";
import { GlassCard, SectionHeading } from "@/components/common/GlassCard";
import { GeoMap } from "@/components/map/GeoMap";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Progress } from "@/components/ui/progress";
import * as api from "@/lib/api";
import { useApp } from "@/lib/app-state";
import { formatDateTime, relativeTime } from "@/lib/format";
import { CATEGORIES } from "@/lib/types";

export const Route = createFileRoute("/app/incidents")({
  component: Page,
});

const INCIDENT_STATUSES = ["OPEN", "IN_PROGRESS", "INVESTIGATING", "RESOLVED", "CLOSED"];
const PRIORITIES = ["CRITICAL", "HIGH", "MEDIUM", "LOW"];

export function Page() {
  const { user, refetchData } = useApp();
  const navigate = useNavigate();

  const [incidents, setIncidents] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<string>("");
  const [incidentDetail, setIncidentDetail] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [updating, setUpdating] = useState(false);

  // Filters
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("all");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");

  const fetchIncidents = async () => {
    setLoading(true);
    try {
      const data = await api.listIncidents();
      if (Array.isArray(data)) {
        setIncidents(data);
        if (data.length > 0 && !selectedId) {
          setSelectedId(data[0].id);
        }
      }
    } catch (err) {
      console.warn("Failed to fetch incidents:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchIncidents();
  }, []);

  // Fetch Incident Detail when selectedId changes
  useEffect(() => {
    if (!selectedId) return;
    setLoadingDetail(true);
    api.getIncident(selectedId)
      .then((detail) => {
        setIncidentDetail(detail || incidents.find((i) => i.id === selectedId));
      })
      .finally(() => setLoadingDetail(false));
  }, [selectedId, incidents]);

  const filteredIncidents = useMemo(() => {
    return incidents.filter((inc) => {
      const matchSearch =
        !search ||
        (inc.title && inc.title.toLowerCase().includes(search.toLowerCase())) ||
        (inc.category && inc.category.toLowerCase().includes(search.toLowerCase())) ||
        (inc.address && inc.address.toLowerCase().includes(search.toLowerCase())) ||
        (inc.id && inc.id.includes(search));
      const matchStatus = statusFilter === "all" || inc.status === statusFilter;
      const matchCategory = categoryFilter === "all" || inc.category === categoryFilter;
      const matchPriority = priorityFilter === "all" || inc.priority_level === priorityFilter;
      return matchSearch && matchStatus && matchCategory && matchPriority;
    });
  }, [incidents, search, statusFilter, categoryFilter, priorityFilter]);

  const activeIncident = incidentDetail || incidents.find((i) => i.id === selectedId) || incidents[0];

  const handleStatusChange = async (newStatus: string) => {
    if (!activeIncident) return;
    setUpdating(true);
    try {
      await api.updateIncidentStatus(activeIncident.id, newStatus, `Status updated by ${user?.name || "Officer"}`);
      toast.success(`Incident status updated to ${newStatus}`);
      await fetchIncidents();
      await refetchData();
    } catch (err: any) {
      toast.error(err.message || "Failed to update incident status.");
    } finally {
      setUpdating(false);
    }
  };

  const handleRecalculatePriority = async () => {
    if (!activeIncident) return;
    setUpdating(true);
    try {
      const res = await api.recalculatePriority(activeIncident.id);
      toast.success(`Priority recalculated: ${res.priority_level} (${res.final_score})`);
      await fetchIncidents();
    } catch (err: any) {
      toast.error("Priority recalculation failed.");
    } finally {
      setUpdating(false);
    }
  };

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="Officer Control Room"
        title="Incident Console"
        description="Monitor multi-complaint incident clusters, review priority factor breakdowns, inspect GIS mapping, and execute status resolutions."
      />

      {/* Toolbar & Filters */}
      <GlassCard className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search incident clusters, titles, locations…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 h-9"
          />
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="h-9 w-[130px]">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Statuses</SelectItem>
              {INCIDENT_STATUSES.map((s) => (
                <SelectItem key={s} value={s}>
                  {s.replace(/_/g, " ")}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select value={categoryFilter} onValueChange={setCategoryFilter}>
            <SelectTrigger className="h-9 w-[140px]">
              <SelectValue placeholder="Category" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Categories</SelectItem>
              {CATEGORIES.map((c) => (
                <SelectItem key={c} value={c}>
                  {c}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>

          <Select value={priorityFilter} onValueChange={setPriorityFilter}>
            <SelectTrigger className="h-9 w-[130px]">
              <SelectValue placeholder="Priority" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Priorities</SelectItem>
              {PRIORITIES.map((p) => (
                <SelectItem key={p} value={p}>
                  {p}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </GlassCard>

      {/* Layout Grid */}
      <div className="grid gap-4 xl:grid-cols-3">
        {/* Incident Queue List */}
        <div className="space-y-3 xl:col-span-1">
          <p className="text-xs font-semibold text-muted-foreground uppercase tracking-wide px-1">
            Active Incident Queue ({filteredIncidents.length})
          </p>

          {loading ? (
            <GlassCard className="p-6 text-center text-xs text-muted-foreground">
              Loading incident queue from database…
            </GlassCard>
          ) : filteredIncidents.length === 0 ? (
            <GlassCard className="p-6 text-center text-xs text-muted-foreground">
              No incidents match the active filters.
            </GlassCard>
          ) : (
            <div className="space-y-2.5 max-h-[720px] overflow-y-auto pr-1">
              {filteredIncidents.map((inc) => {
                const isSelected = activeIncident?.id === inc.id;
                return (
                  <button
                    key={inc.id}
                    onClick={() => setSelectedId(inc.id)}
                    className={`w-full text-left rounded-2xl border p-3.5 transition-all ${
                      isSelected
                        ? "border-primary bg-primary/[0.08] shadow-sm"
                        : "border-border bg-card/60 hover:border-primary/40 hover:bg-card"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-[11px] text-muted-foreground">
                        {inc.incident_code || `INC-${inc.id.slice(0, 6).toUpperCase()}`}
                      </span>
                      <div className="flex items-center gap-1.5">
                        <PriorityBadge priority={inc.priority_level || "MEDIUM"} />
                        <StatusBadge status={inc.status} />
                      </div>
                    </div>
                    <p className="mt-1.5 line-clamp-1 text-sm font-semibold">{inc.title}</p>
                    <p className="mt-0.5 line-clamp-1 text-xs text-muted-foreground">{inc.address || "Hyderabad"}</p>
                    <div className="mt-2.5 flex items-center justify-between text-[11px] text-muted-foreground border-t border-border/40 pt-2">
                      <span className="flex items-center gap-1">
                        <Layers className="h-3 w-3 text-primary" /> {inc.complaint_count || 1} Linked Complaint(s)
                      </span>
                      <span>{inc.age_hours ? `${inc.age_hours}h active` : relativeTime(inc.created_at)}</span>
                    </div>
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Incident Detail Console */}
        <div className="space-y-4 xl:col-span-2">
          {activeIncident ? (
            <>
              {/* Header & Status Change Actions */}
              <GlassCard className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div>
                    <span className="font-mono text-xs text-muted-foreground">
                      {activeIncident.incident_code || `INC-${activeIncident.id.slice(0, 6).toUpperCase()}`}
                    </span>
                    <h2 className="text-lg font-semibold">{activeIncident.title}</h2>
                    <p className="text-xs text-muted-foreground">
                      {activeIncident.category} · {activeIncident.address || "Hyderabad"} · Created {formatDateTime(activeIncident.created_at)}
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <PriorityBadge priority={activeIncident.priority_level || "MEDIUM"} />
                    <StatusBadge status={activeIncident.status} />
                  </div>
                </div>

                {/* Status Resolution Actions */}
                <div className="flex flex-wrap items-center gap-2 border-t border-border pt-3">
                  <span className="text-xs font-semibold text-muted-foreground">Update Status:</span>
                  {INCIDENT_STATUSES.map((st) => (
                    <Button
                      key={st}
                      variant={activeIncident.status === st ? "default" : "outline"}
                      size="sm"
                      disabled={updating}
                      onClick={() => handleStatusChange(st)}
                      className="h-8 text-xs"
                    >
                      {st.replace(/_/g, " ")}
                    </Button>
                  ))}
                  <Button
                    variant="ghost"
                    size="sm"
                    disabled={updating}
                    onClick={handleRecalculatePriority}
                    className="ml-auto h-8 gap-1.5 text-xs text-primary"
                  >
                    <RefreshCw className={`h-3.5 w-3.5 ${updating ? "animate-spin" : ""}`} /> Recalculate Priority
                  </Button>
                </div>
              </GlassCard>

              {/* Priority & AI Factor Breakdown */}
              <GlassCard>
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <Sparkles className="h-4 w-4 text-primary" />
                    <p className="text-sm font-semibold">Priority Engine Factors</p>
                  </div>
                  <span className="font-mono text-xs font-bold text-primary">
                    Score: {activeIncident.priority_score ? activeIncident.priority_score.toFixed(2) : "0.75"}
                  </span>
                </div>
                <div className="mt-3 space-y-2 text-xs">
                  {activeIncident.priority_history && activeIncident.priority_history.length > 0 && activeIncident.priority_history[0].factor_breakdown ? (
                    activeIncident.priority_history[0].factor_breakdown.map((fb: any, idx: number) => (
                      <div key={idx} className="space-y-1">
                        <div className="flex justify-between">
                          <span className="font-medium">{fb.factor_name || fb.name || "Factor"}</span>
                          <span className="font-mono text-muted-foreground">{Math.round((fb.weight || 0.25) * 100)}%</span>
                        </div>
                        <Progress value={(fb.weight || 0.25) * 100} className="h-1.5" />
                      </div>
                    ))
                  ) : (
                    <div className="grid gap-2 sm:grid-cols-3 text-muted-foreground">
                      <div className="rounded-xl border border-border/50 bg-muted/40 p-2.5">
                        <p className="font-semibold text-foreground">NLP Severity</p>
                        <p className="mt-0.5 text-[11px]">High risk keywords</p>
                      </div>
                      <div className="rounded-xl border border-border/50 bg-muted/40 p-2.5">
                        <p className="font-semibold text-foreground">SLA Clocks</p>
                        <p className="mt-0.5 text-[11px]">Department SLA target</p>
                      </div>
                      <div className="rounded-xl border border-border/50 bg-muted/40 p-2.5">
                        <p className="font-semibold text-foreground">Cluster Density</p>
                        <p className="mt-0.5 text-[11px]">{activeIncident.complaint_count || 1} Corroborating reports</p>
                      </div>
                    </div>
                  )}
                </div>
              </GlassCard>

              {/* GIS Map Location */}
              {activeIncident.latitude && activeIncident.longitude ? (
                <GlassCard>
                  <p className="text-sm font-semibold mb-3">GIS Location & Pin</p>
                  <GeoMap
                    points={[
                      {
                        id: activeIncident.id,
                        reference: activeIncident.incident_code || "INC",
                        title: activeIncident.title,
                        category: activeIncident.category || "Roads",
                        priority: activeIncident.priority_level || "MEDIUM",
                        status: activeIncident.status,
                        isEmergency: activeIncident.priority_level === "CRITICAL",
                        address: activeIncident.address || "",
                        lat: activeIncident.latitude,
                        lng: activeIncident.longitude,
                      },
                    ]}
                    center={[activeIncident.latitude, activeIncident.longitude]}
                    zoom={14}
                    height={260}
                  />
                </GlassCard>
              ) : null}

              {/* Linked Complaints List */}
              <GlassCard>
                <p className="text-sm font-semibold">Linked Complaints ({activeIncident.complaint_count || (activeIncident.complaint_ids ? activeIncident.complaint_ids.length : 1)})</p>
                <div className="mt-3 space-y-2">
                  {activeIncident.complaint_ids && activeIncident.complaint_ids.length > 0 ? (
                    activeIncident.complaint_ids.map((cid: string) => (
                      <div
                        key={cid}
                        onClick={() => navigate({ to: "/app/complaints/$id", params: { id: cid } })}
                        className="flex items-center justify-between rounded-xl border border-border/60 bg-card/60 p-3 hover:border-primary/40 cursor-pointer"
                      >
                        <div>
                          <span className="font-mono text-xs text-primary font-semibold">SR-{cid.slice(0, 6).toUpperCase()}</span>
                          <p className="text-xs text-muted-foreground mt-0.5">Click to inspect citizen complaint file & evidence</p>
                        </div>
                        <Button variant="ghost" size="sm" className="h-7 text-xs">
                          Open Details →
                        </Button>
                      </div>
                    ))
                  ) : (
                    <p className="text-xs text-muted-foreground">Complaint records attached to this incident.</p>
                  )}
                </div>
              </GlassCard>

              {/* Timeline Feed */}
              <GlassCard>
                <p className="text-sm font-semibold">Incident Timeline</p>
                {activeIncident.timeline && activeIncident.timeline.length > 0 ? (
                  <ol className="mt-4 space-y-3">
                    {activeIncident.timeline.map((t: any, idx: number) => (
                      <li key={t.id || idx} className="relative pl-5 text-xs">
                        <span className="absolute left-0 top-1 h-2 w-2 rounded-full bg-primary" />
                        <div className="flex justify-between font-semibold">
                          <span>{t.title}</span>
                          <span className="text-muted-foreground font-normal">{formatDateTime(t.created_at)}</span>
                        </div>
                        <p className="text-muted-foreground mt-0.5">{t.actor ? `Actor: ${t.actor}` : ""}</p>
                      </li>
                    ))}
                  </ol>
                ) : (
                  <p className="mt-2 text-xs text-muted-foreground">Initial incident created. Further status changes will be logged here.</p>
                )}
              </GlassCard>
            </>
          ) : (
            <GlassCard className="p-8 text-center text-muted-foreground text-sm">
              Select an incident from the queue to view details.
            </GlassCard>
          )}
        </div>
      </div>
    </div>
  );
}
