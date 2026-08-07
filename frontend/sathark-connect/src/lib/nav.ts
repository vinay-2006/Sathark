import {
  Activity,
  BarChart3,
  Bell,
  Building2,
  ClipboardList,
  FileText,
  Gauge,
  History,
  LayoutDashboard,
  Map,
  Settings,
  ShieldAlert,
  UserCog,
  UserRound,
  Users,
  type LucideIcon,
} from "lucide-react";

import type { Role } from "./types";

export interface NavItem {
  label: string;
  to: string;
  icon: LucideIcon;
  roles: Role[];
  emergency?: boolean;
}

export interface NavGroup {
  label: string;
  items: NavItem[];
}

export const NAV_GROUPS: NavGroup[] = [
  {
    label: "Workspace",
    items: [
      { label: "Dashboard", to: "/app/dashboard", icon: LayoutDashboard, roles: ["citizen", "officer", "admin"] },
      { label: "Register complaint", to: "/app/complaints/new", icon: ClipboardList, roles: ["citizen", "admin"] },
      { label: "Emergency SOS", to: "/app/sos", icon: ShieldAlert, roles: ["citizen", "officer", "admin"], emergency: true },
      { label: "Track complaint", to: "/app/track", icon: Activity, roles: ["citizen", "officer", "admin"] },
      { label: "My complaints", to: "/app/complaints", icon: History, roles: ["citizen"] },
    ],
  },
  {
    label: "Operations",
    items: [
      { label: "Incident management", to: "/app/incidents", icon: Gauge, roles: ["officer", "admin"] },
      { label: "City map & heatmap", to: "/app/map", icon: Map, roles: ["officer", "admin"] },
      { label: "Analytics", to: "/app/analytics", icon: BarChart3, roles: ["officer", "admin"] },
      { label: "Reports", to: "/app/reports", icon: FileText, roles: ["officer", "admin"] },
    ],
  },
  {
    label: "Administration",
    items: [
      { label: "Users", to: "/app/users", icon: Users, roles: ["admin"] },
      { label: "Officers", to: "/app/officers", icon: UserCog, roles: ["admin"] },
      { label: "Departments", to: "/app/departments", icon: Building2, roles: ["admin"] },
      { label: "Audit logs", to: "/app/audit-logs", icon: History, roles: ["admin"] },
    ],
  },
  {
    label: "Account",
    items: [
      { label: "Notifications", to: "/app/notifications", icon: Bell, roles: ["citizen", "officer", "admin"] },
      { label: "Profile", to: "/app/profile", icon: UserRound, roles: ["citizen", "officer", "admin"] },
      { label: "Settings", to: "/app/settings", icon: Settings, roles: ["citizen", "officer", "admin"] },
    ],
  },
];

export const ROLE_LABEL: Record<Role, string> = {
  citizen: "Citizen",
  officer: "Officer",
  admin: "Administrator",
};