import { NOW } from "./mock/seed";
import type { Complaint, Department, Priority } from "./types";

const MONTHS = ["Sep", "Oct", "Nov", "Dec", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug"];

export function monthlyTrend(complaints: Complaint[]) {
  const buckets = new Map<string, { label: string; registered: number; resolved: number; emergency: number }>();
  for (let i = 11; i >= 0; i--) {
    const d = new Date(NOW.getFullYear(), NOW.getMonth() - i, 1);
    const key = `${d.getFullYear()}-${d.getMonth()}`;
    buckets.set(key, { label: MONTHS[11 - i]!, registered: 0, resolved: 0, emergency: 0 });
  }
  complaints.forEach((c) => {
    const d = new Date(c.createdAt);
    const key = `${d.getFullYear()}-${d.getMonth()}`;
    const b = buckets.get(key);
    if (!b) return;
    b.registered += 1;
    if (c.resolvedAt) b.resolved += 1;
    if (c.isEmergency) b.emergency += 1;
  });
  return [...buckets.values()];
}

export function byCategory(complaints: Complaint[]) {
  const m = new Map<string, number>();
  complaints.forEach((c) => m.set(c.category, (m.get(c.category) ?? 0) + 1));
  return [...m.entries()].map(([label, value]) => ({ label, value })).sort((a, b) => b.value - a.value);
}

export function byPriority(complaints: Complaint[]) {
  const order: Priority[] = ["LOW", "MEDIUM", "HIGH", "CRITICAL"];
  return order.map((p) => ({ label: p, value: complaints.filter((c) => c.priority === p).length }));
}

export function byStatus(complaints: Complaint[]) {
  const m = new Map<string, number>();
  complaints.forEach((c) => m.set(c.status.replace(/_/g, " "), (m.get(c.status.replace(/_/g, " ")) ?? 0) + 1));
  return [...m.entries()].map(([label, value]) => ({ label, value }));
}

export function departmentPerformance(complaints: Complaint[], departments: Department[]) {
  return departments.map((d) => {
    const own = complaints.filter((c) => c.departmentId === d.id);
    const resolved = own.filter((c) => c.resolvedAt).length;
    return {
      id: d.id,
      label: d.code,
      name: d.name,
      total: own.length,
      resolved,
      open: own.length - resolved,
      rate: own.length ? Math.round((resolved / own.length) * 100) : 0,
      value: own.length,
      slaHours: d.slaHours,
      officers: d.officers,
    };
  });
}

export function kpis(complaints: Complaint[]) {
  const resolved = complaints.filter((c) => c.resolvedAt).length;
  const open = complaints.filter((c) => !["RESOLVED", "CLOSED"].includes(c.status)).length;
  const emergency = complaints.filter((c) => c.isEmergency).length;
  const critical = complaints.filter((c) => c.priority === "CRITICAL").length;
  const durations = complaints
    .filter((c) => c.resolvedAt)
    .map((c) => (new Date(c.resolvedAt!).getTime() - new Date(c.createdAt).getTime()) / 3600000);
  const avg = durations.length ? durations.reduce((a, b) => a + b, 0) / durations.length : 0;
  const slaBreached = complaints.filter((c) => !c.resolvedAt && new Date(c.slaDueAt) < NOW).length;
  return {
    total: complaints.length,
    open,
    resolved,
    emergency,
    critical,
    resolutionRate: complaints.length ? Math.round((resolved / complaints.length) * 100) : 0,
    avgResolutionHours: Number(avg.toFixed(1)),
    slaBreached,
  };
}

export function toMapPoints(complaints: Complaint[]) {
  return complaints.map((c) => ({
    id: c.id,
    lat: c.lat,
    lng: c.lng,
    title: c.title,
    reference: c.reference,
    category: c.category,
    priority: c.priority,
    status: c.status,
    isEmergency: c.isEmergency,
    address: c.address,
  }));
}
