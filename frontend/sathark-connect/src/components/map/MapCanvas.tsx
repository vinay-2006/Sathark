import "leaflet/dist/leaflet.css";

import { useEffect, useMemo } from "react";
import { CircleMarker, MapContainer, Marker, Popup, TileLayer, useMap, useMapEvents } from "react-leaflet";
import L from "leaflet";

import { PriorityBadge } from "@/components/common/Badges";
import { cn } from "@/lib/utils";
import type { GeoMapProps } from "./map-types";

const priorityColor: Record<string, string> = {
  LOW: "#64748b",
  MEDIUM: "#38bdf8",
  HIGH: "#f59e0b",
  CRITICAL: "#ef4444",
};

function pinIcon(color: string, emergency: boolean, isIncident: boolean) {
  const shapeStyle = isIncident ? "transform:rotate(45deg);border-radius:4px;" : "border-radius:50%;";
  return L.divIcon({
    className: "",
    html: `<span style="display:block;width:18px;height:18px;${shapeStyle}background:${color};border:3px solid rgba(255,255,255,.95);box-shadow:0 4px 12px rgba(15,23,42,.45)${emergency ? ";animation:sathark-ping 1.6s infinite" : ""}"></span>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9],
  });
}

function PickerLayer({ onPick }: { onPick: (c: { lat: number; lng: number }) => void }) {
  useMapEvents({
    click(e) {
      onPick({ lat: Number(e.latlng.lat.toFixed(6)), lng: Number(e.latlng.lng.toFixed(6)) });
    },
  });
  return null;
}

function Recenter({ center, zoom, points }: { center: [number, number]; zoom: number; points: any[] }) {
  const map = useMap();
  useEffect(() => {
    map.setView(center, zoom);
  }, [center[0], center[1], zoom, map]);
  return null;
}

export default function MapCanvas({
  points = [],
  center = [17.385, 78.4867],
  zoom = 11,
  heatmap = false,
  picker = false,
  value = null,
  onPick,
  className,
  height = 420,
}: GeoMapProps) {
  const clusters = useMemo(() => {
    if (!heatmap) return [];
    const cell = 0.02;
    const buckets = new Map<string, { lat: number; lng: number; count: number; critical: number }>();
    points.forEach((p) => {
      const key = `${Math.round(p.lat / cell)}:${Math.round(p.lng / cell)}`;
      const b = buckets.get(key) ?? { lat: 0, lng: 0, count: 0, critical: 0 };
      b.lat = (b.lat * b.count + p.lat) / (b.count + 1);
      b.lng = (b.lng * b.count + p.lng) / (b.count + 1);
      b.count += 1;
      if (p.priority === "CRITICAL") b.critical += 1;
      buckets.set(key, b);
    });
    return [...buckets.values()];
  }, [points, heatmap]);

  const max = Math.max(1, ...clusters.map((c) => c.count));

  return (
    <div className={cn("overflow-hidden rounded-2xl border border-border", className)} style={{ height }}>
      <style>{`@keyframes sathark-ping{0%{box-shadow:0 0 0 0 rgba(239,68,68,.55)}70%{box-shadow:0 0 0 16px rgba(239,68,68,0)}100%{box-shadow:0 0 0 0 rgba(239,68,68,0)}}`}</style>
      <MapContainer center={center} zoom={zoom} scrollWheelZoom style={{ height: "100%", width: "100%" }}>
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <Recenter center={center} zoom={zoom} points={points} />
        {picker && onPick ? <PickerLayer onPick={onPick} /> : null}

        {heatmap
          ? clusters.map((c, i) => (
              <CircleMarker
                key={`h-${i}`}
                center={[c.lat, c.lng]}
                radius={12 + (c.count / max) * 26}
                pathOptions={{
                  color: c.critical > 0 ? "#ef4444" : "#0ea5e9",
                  fillColor: c.critical > 0 ? "#ef4444" : "#0ea5e9",
                  fillOpacity: 0.16 + (c.count / max) * 0.34,
                  weight: 1,
                }}
              >
                <Popup>
                  <p className="text-sm font-semibold">{c.count} complaints/incidents in cell</p>
                  <p className="text-xs text-muted-foreground">{c.critical} critical priority</p>
                </Popup>
              </CircleMarker>
            ))
          : null}

        {points.map((p) => {
          const isIncident = p.type === "incident";
          return (
            <Marker
              key={`${p.type || "p"}-${p.id}`}
              position={[p.lat, p.lng]}
              icon={pinIcon(priorityColor[p.priority] ?? "#0ea5e9", p.isEmergency, isIncident)}
            >
              <Popup>
                <div className="min-w-[210px] space-y-1.5 p-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-mono text-[11px] text-muted-foreground">{p.reference}</span>
                    <span className={`text-[10px] font-bold uppercase tracking-wider px-1.5 py-0.5 rounded ${isIncident ? "bg-amber-500/20 text-amber-500" : "bg-primary/20 text-primary"}`}>
                      {isIncident ? "Incident Cluster" : "Complaint"}
                    </span>
                  </div>
                  <p className="text-sm font-semibold leading-snug">{p.title}</p>
                  <p className="text-xs text-muted-foreground">{p.address}</p>
                  <div className="flex items-center gap-1.5 pt-1">
                    <PriorityBadge priority={p.priority} />
                    <span className="text-[11px] text-muted-foreground">{p.status.replace(/_/g, " ")}</span>
                  </div>
                  {isIncident && p.complaintCount ? (
                    <p className="text-[11px] font-semibold text-primary">{p.complaintCount} linked complaint(s)</p>
                  ) : null}
                  <div className="pt-2 border-t border-border/50">
                    <a
                      href={isIncident ? `/app/incidents` : `/app/complaints/${p.id}`}
                      className="inline-block text-xs font-semibold text-primary hover:underline"
                    >
                      {isIncident ? "View Incident →" : "View Complaint →"}
                    </a>
                  </div>
                </div>
              </Popup>
            </Marker>
          );
        })}

        {value ? (
          <CircleMarker
            center={[value.lat, value.lng]}
            radius={11}
            pathOptions={{ color: "#0ea5e9", fillColor: "#0ea5e9", fillOpacity: 0.65, weight: 3 }}
          />
        ) : null}
      </MapContainer>
    </div>
  );
}