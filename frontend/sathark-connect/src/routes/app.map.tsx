import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertCircle,
  CheckCircle2,
  Filter,
  Flame,
  Layers,
  MapPin,
  RefreshCw,
  Search,
  ShieldAlert,
} from "lucide-react";

import { GlassCard, SectionHeading } from "@/components/common/GlassCard";
import { GeoMap } from "@/components/map/GeoMap";
import type { MapPoint } from "@/components/map/map-types";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Switch } from "@/components/ui/switch";
import * as api from "@/lib/api";
import { useApp } from "@/lib/app-state";
import { CATEGORIES } from "@/lib/types";

export const Route = createFileRoute("/app/map")({
  component: Page,
});

const STATUS_OPTIONS = ["submitted", "under_review", "assigned", "in_progress", "resolved", "closed"];
const PRIORITY_OPTIONS = ["CRITICAL", "HIGH", "MEDIUM", "LOW"];

export function Page() {
  const { visibleComplaints, refetchData } = useApp();
  const [incidents, setIncidents] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  // Filters
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("all");
  const [statusFilter, setStatusFilter] = useState("all");
  const [priorityFilter, setPriorityFilter] = useState("all");
  const [entityFilter, setEntityFilter] = useState("both");
  const [heatmapMode, setHeatmapMode] = useState(false);

  const fetchMapData = async () => {
    setLoading(true);
    try {
      await refetchData();
      const incData = await api.listIncidents();
      if (Array.isArray(incData)) {
        setIncidents(incData);
      }
    } catch (err) {
      console.warn("Error fetching map incidents:", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchMapData();
  }, []);

  // Data Quality Audit
  const isValidCoord = (lat: any, lng: any) =>
    typeof lat === "number" && typeof lng === "number" && !isNaN(lat) && !isNaN(lng) && lat >= -90 && lat <= 90 && lng >= -180 && lng <= 180 && (lat !== 0 || lng !== 0);

  const mappableComplaints = useMemo(
    () => visibleComplaints.filter((c) => isValidCoord(c.lat, c.lng)),
    [visibleComplaints]
  );

  const mappableIncidents = useMemo(
    () => incidents.filter((inc) => isValidCoord(inc.latitude || inc.location_lat, inc.longitude || inc.location_lng)),
    [incidents]
  );

  // Convert complaints + incidents to MapPoint[]
  const allMapPoints = useMemo<MapPoint[]>(() => {
    const points: MapPoint[] = [];

    if (entityFilter === "both" || entityFilter === "complaints") {
      mappableComplaints.forEach((c) => {
        points.push({
          id: c.id,
          type: "complaint",
          lat: c.lat,
          lng: c.lng,
          title: c.title,
          reference: c.reference,
          category: c.category,
          priority: (c.priority as any) || "MEDIUM",
          status: c.status,
          isEmergency: c.isEmergency || c.priority === "CRITICAL",
          address: c.address || "Hyderabad",
          createdAt: c.createdAt,
        });
      });
    }

    if (entityFilter === "both" || entityFilter === "incidents") {
      mappableIncidents.forEach((inc) => {
        points.push({
          id: inc.id,
          type: "incident",
          lat: inc.latitude || inc.location_lat,
          lng: inc.longitude || inc.location_lng,
          title: inc.title,
          reference: inc.incident_code || `INC-${inc.id.slice(0, 6).toUpperCase()}`,
          category: inc.category || "Roads",
          priority: (inc.priority_level as any) || "MEDIUM",
          status: inc.status,
          isEmergency: inc.priority_level === "CRITICAL",
          address: inc.address || "Hyderabad",
          complaintCount: inc.complaint_count || (inc.complaint_ids ? inc.complaint_ids.length : 1),
          createdAt: inc.created_at,
        });
      });
    }

    return points;
  }, [mappableComplaints, mappableIncidents, entityFilter]);

  // Apply Live Search & Dropdown Filters
  const filteredPoints = useMemo(() => {
    return allMapPoints.filter((p) => {
      const matchSearch =
        !search ||
        p.title.toLowerCase().includes(search.toLowerCase()) ||
        p.category.toLowerCase().includes(search.toLowerCase()) ||
        p.address.toLowerCase().includes(search.toLowerCase()) ||
        p.reference.toLowerCase().includes(search.toLowerCase());

      const matchCategory = categoryFilter === "all" || p.category.toLowerCase() === categoryFilter.toLowerCase();
      const matchStatus = statusFilter === "all" || p.status.toLowerCase() === statusFilter.toLowerCase();
      const matchPriority = priorityFilter === "all" || p.priority.toUpperCase() === priorityFilter.toUpperCase();

      return matchSearch && matchCategory && matchStatus && matchPriority;
    });
  }, [allMapPoints, search, categoryFilter, statusFilter, priorityFilter]);

  // Center calculation based on filtered points
  const mapCenter: [number, number] = useMemo(() => {
    if (filteredPoints.length > 0) {
      const latSum = filteredPoints.reduce((acc, p) => acc + p.lat, 0);
      const lngSum = filteredPoints.reduce((acc, p) => acc + p.lng, 0);
      return [latSum / filteredPoints.length, lngSum / filteredPoints.length];
    }
    return [17.385, 78.4867]; // Default Hyderabad coordinates
  }, [filteredPoints]);

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="GIS Command Center"
        title="City Map & Heatmap"
        description="Interactive geographic visualization of reported civic complaints and municipal incident clusters in real-time."
        actions={
          <Button variant="outline" size="sm" onClick={fetchMapData} disabled={loading} className="gap-1.5 text-xs">
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} /> Refresh GIS Layer
          </Button>
        }
      />

      {/* Quality Audit Bar & Stats */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <GlassCard className="p-4">
          <p className="text-xs font-medium text-muted-foreground">Mappable Complaints</p>
          <p className="mt-1 font-mono text-xl font-bold text-primary">
            {mappableComplaints.length} <span className="text-xs font-normal text-muted-foreground">/ {visibleComplaints.length} total</span>
          </p>
        </GlassCard>
        <GlassCard className="p-4">
          <p className="text-xs font-medium text-muted-foreground">Mappable Incident Clusters</p>
          <p className="mt-1 font-mono text-xl font-bold text-amber-500">
            {mappableIncidents.length} <span className="text-xs font-normal text-muted-foreground">/ {incidents.length} total</span>
          </p>
        </GlassCard>
        <GlassCard className="p-4">
          <p className="text-xs font-medium text-muted-foreground">Active Map Markers</p>
          <p className="mt-1 font-mono text-xl font-bold">{filteredPoints.length}</p>
        </GlassCard>
        <GlassCard className="p-4 flex items-center justify-between">
          <div>
            <p className="text-xs font-medium text-muted-foreground">Density Heatmap</p>
            <p className="text-xs font-semibold text-foreground mt-0.5">{heatmapMode ? "ON (Cluster View)" : "OFF (Pins View)"}</p>
          </div>
          <Switch checked={heatmapMode} onCheckedChange={setHeatmapMode} />
        </GlassCard>
      </div>

      {/* Filters Toolbar */}
      <GlassCard className="flex flex-wrap items-center gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="absolute left-3 top-2.5 h-4 w-4 text-muted-foreground" />
          <Input
            placeholder="Search address, title, reference…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="pl-9 h-9"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Select value={entityFilter} onValueChange={setEntityFilter}>
            <SelectTrigger className="h-9 w-[130px]">
              <SelectValue placeholder="Entity" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="both">Both Types</SelectItem>
              <SelectItem value="complaints">Complaints Only</SelectItem>
              <SelectItem value="incidents">Incidents Only</SelectItem>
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

          <Select value={statusFilter} onValueChange={setStatusFilter}>
            <SelectTrigger className="h-9 w-[130px]">
              <SelectValue placeholder="Status" />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="all">All Statuses</SelectItem>
              {STATUS_OPTIONS.map((s) => (
                <SelectItem key={s} value={s}>
                  {s.replace(/_/g, " ").toUpperCase()}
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
              {PRIORITY_OPTIONS.map((p) => (
                <SelectItem key={p} value={p}>
                  {p}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
        </div>
      </GlassCard>

      {/* Leaflet Map Canvas */}
      <GlassCard className="p-0 overflow-hidden">
        {filteredPoints.length === 0 ? (
          <div className="grid place-items-center h-[520px] p-6 text-center text-muted-foreground">
            <div>
              <MapPin className="mx-auto h-10 w-10 text-muted-foreground/40" />
              <h3 className="mt-3 text-base font-semibold text-foreground">No GIS points match active filters</h3>
              <p className="mt-1 text-xs text-muted-foreground">Try clearing your filters or selecting a different category/status.</p>
            </div>
          </div>
        ) : (
          <GeoMap points={filteredPoints} center={mapCenter} zoom={12} height={540} heatmap={heatmapMode} />
        )}
      </GlassCard>
    </div>
  );
}
