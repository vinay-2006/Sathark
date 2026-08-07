import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { toast } from "sonner";

import * as api from "./api";
import { AUDIT_LOGS, COMPLAINTS, DEPARTMENTS, NOTIFICATIONS, NOW, USERS } from "./mock/seed";
import {
  STATUS_FLOW,
  type AppUser,
  type AuditLog,
  type Complaint,
  type ComplaintStatus,
  type Department,
  type LanguageCode,
  type Notification,
  type Role,
} from "./types";

type Theme = "light" | "dark";

interface AppState {
  hydrated: boolean;
  token: string | null;
  user: AppUser | null;
  theme: Theme;
  language: LanguageCode;
  users: AppUser[];
  complaints: Complaint[];
  departments: Department[];
  notifications: Notification[];
  auditLogs: AuditLog[];
  signIn: (email: string, password: string) => Promise<AppUser>;
  signUp: (input: Parameters<typeof api.register>[0]) => Promise<AppUser>;
  signOut: () => void;
  setTheme: (t: Theme) => void;
  setLanguage: (l: LanguageCode) => void;
  updateProfile: (patch: Partial<AppUser>) => void;
  addComplaint: (c: Complaint) => void;
  updateComplaintStatus: (id: string, status: ComplaintStatus, note: string) => void;
  addRemark: (id: string, text: string) => void;
  assignComplaint: (id: string, officerId: string) => void;
  mergeComplaint: (id: string, intoId: string) => void;
  upsertUser: (user: AppUser) => void;
  toggleUserStatus: (id: string) => void;
  upsertDepartment: (dept: Department) => void;
  markNotification: (id: string, read: boolean) => void;
  markAllRead: () => void;
  pushNotification: (n: Omit<Notification, "id" | "at" | "read">) => void;
  log: (action: AuditLog["action"], target: string, detail: string) => void;
  visibleComplaints: Complaint[];
  myNotifications: Notification[];
  unreadCount: number;
}

const AppStateContext = createContext<AppState | null>(null);
const STORAGE_KEY = "sathark.session";
const PREF_KEY = "sathark.prefs";

export function AppStateProvider({ children }: { children: ReactNode }) {
  const [hydrated, setHydrated] = useState(false);
  const [token, setToken] = useState<string | null>(null);
  const [user, setUser] = useState<AppUser | null>(null);
  const [theme, setThemeState] = useState<Theme>("light");
  const [language, setLanguage] = useState<LanguageCode>("en");
  const [users, setUsers] = useState<AppUser[]>(USERS);
  const [complaints, setComplaints] = useState<Complaint[]>(COMPLAINTS);
  const [departments, setDepartments] = useState<Department[]>(DEPARTMENTS);
  const [notifications, setNotifications] = useState<Notification[]>(NOTIFICATIONS);
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>(AUDIT_LOGS);

  useEffect(() => {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as { token: string; user: AppUser };
        setToken(parsed.token);
        setUser(parsed.user);
      }
      const prefs = localStorage.getItem(PREF_KEY);
      if (prefs) {
        const p = JSON.parse(prefs) as { theme?: Theme; language?: LanguageCode };
        if (p.theme) setThemeState(p.theme);
        if (p.language) setLanguage(p.language);
      }
    } catch {
      /* ignore corrupt storage */
    }
    setHydrated(true);
  }, []);

  useEffect(() => {
    if (!hydrated) return;
    document.documentElement.classList.toggle("dark", theme === "dark");
    localStorage.setItem(PREF_KEY, JSON.stringify({ theme, language }));
  }, [theme, language, hydrated]);

  const persist = (t: string | null, u: AppUser | null) => {
    setToken(t);
    setUser(u);
    if (t && u) localStorage.setItem(STORAGE_KEY, JSON.stringify({ token: t, user: u }));
    else localStorage.removeItem(STORAGE_KEY);
  };

  const log = useCallback(
    (action: AuditLog["action"], target: string, detail: string) => {
      setAuditLogs((prev) => [
        {
          id: `log-live-${prev.length + 1}-${Math.random().toString(36).slice(2, 7)}`,
          at: new Date().toISOString(),
          actor: user?.name ?? "System",
          actorRole: user?.role ?? "admin",
          action,
          target,
          ip: "10.12.4.87",
          detail,
        },
        ...prev,
      ]);
    },
    [user],
  );

  const signIn = async (email: string, password: string) => {
    const res = await api.login(email, password);
    persist(res.token, res.user);
    setAuditLogs((prev) => [
      {
        id: `log-login-${prev.length + 1}`,
        at: new Date().toISOString(),
        actor: res.user.name,
        actorRole: res.user.role,
        action: "LOGIN",
        target: "system",
        ip: "10.12.4.87",
        detail: `Successful password login · role ${res.user.role}`,
      },
      ...prev,
    ]);
    return res.user;
  };

  const signUp = async (input: Parameters<typeof api.register>[0]) => {
    const res = await api.register(input);
    setUsers((prev) => [res.user, ...prev]);
    persist(res.token, res.user);
    return res.user;
  };

  const signOut = () => {
    persist(null, null);
  };

  const addComplaint = (c: Complaint) => {
    setComplaints((prev) => [c, ...prev]);
    log("COMPLAINT_SUBMITTED", c.reference, `Complaint ${c.reference} created with AI category ${c.category}`);
    pushNotification({
      userId: c.citizenId,
      audience: "citizen",
      kind: c.isEmergency ? "emergency" : "status",
      title: c.isEmergency ? `CRITICAL · ${c.emergencyType} reported` : `${c.reference} registered`,
      body: c.isEmergency
        ? "Emergency response team has been alerted. Keep your phone reachable."
        : `Your ${c.category.toLowerCase()} complaint is queued for AI triage and departmental routing.`,
      complaintId: c.id,
    });
  };

  const updateComplaintStatus = (id: string, status: ComplaintStatus, note: string) => {
    setComplaints((prev) =>
      prev.map((c) => {
        if (c.id !== id) return c;
        const at = new Date().toISOString();
        return {
          ...c,
          status,
          updatedAt: at,
          resolvedAt: STATUS_FLOW.indexOf(status) >= 4 ? at : c.resolvedAt,
          timeline: [
            ...c.timeline,
            {
              id: `tl-${at}`,
              at,
              status,
              title: `Status → ${status.replace("_", " ")}`,
              note: note || "Status updated by assigned officer.",
              actor: user?.name ?? "Officer",
            },
          ],
        };
      }),
    );
    const ref = complaints.find((c) => c.id === id)?.reference ?? id;
    log(status === "RESOLVED" ? "RESOLUTION" : "STATUS_UPDATED", ref, `${ref} status changed to ${status}`);
    toast.success(`${ref} updated to ${status.replace("_", " ")}`);
  };

  const addRemark = (id: string, text: string) => {
    const at = new Date().toISOString();
    setComplaints((prev) =>
      prev.map((c) =>
        c.id === id
          ? {
              ...c,
              updatedAt: at,
              remarks: [...c.remarks, { id: `rem-${at}`, author: user?.name ?? "Officer", at, text }],
              timeline: [
                ...c.timeline,
                { id: `tl-r-${at}`, at, status: "REMARK" as const, title: "Officer remark added", note: text, actor: user?.name ?? "Officer" },
              ],
            }
          : c,
      ),
    );
    toast.success("Remark added to case file");
  };

  const assignComplaint = (id: string, officerId: string) => {
    const officer = users.find((u) => u.id === officerId);
    const at = new Date().toISOString();
    setComplaints((prev) =>
      prev.map((c) =>
        c.id === id
          ? {
              ...c,
              officerId,
              status: STATUS_FLOW.indexOf(c.status) < 2 ? "ASSIGNED" : c.status,
              updatedAt: at,
              timeline: [
                ...c.timeline,
                { id: `tl-a-${at}`, at, status: "ASSIGNMENT" as const, title: "Officer assigned", note: `Assigned to ${officer?.name ?? "officer"}.`, actor: user?.name ?? "Control Room" },
              ],
            }
          : c,
      ),
    );
    const ref = complaints.find((c) => c.id === id)?.reference ?? id;
    log("ASSIGNMENT", ref, `${ref} assigned to ${officer?.name ?? officerId}`);
    pushNotification({
      userId: officerId,
      audience: "officer",
      kind: "assignment",
      title: `New assignment · ${ref}`,
      body: `${ref} has been assigned to you by ${user?.name ?? "the control room"}.`,
      complaintId: id,
    });
    toast.success(`${ref} assigned to ${officer?.name ?? "officer"}`);
  };

  const mergeComplaint = (id: string, intoId: string) => {
    const at = new Date().toISOString();
    const target = complaints.find((c) => c.id === intoId);
    setComplaints((prev) =>
      prev.map((c) =>
        c.id === id
          ? {
              ...c,
              status: "CLOSED",
              duplicateOf: intoId,
              duplicateScore: c.duplicateScore ?? 0.91,
              updatedAt: at,
              timeline: [
                ...c.timeline,
                { id: `tl-m-${at}`, at, status: "MERGE" as const, title: "Merged as duplicate", note: `Merged into ${target?.reference ?? intoId}.`, actor: user?.name ?? "Officer" },
              ],
            }
          : c,
      ),
    );
    const ref = complaints.find((c) => c.id === id)?.reference ?? id;
    log("INCIDENT_MERGE", ref, `${ref} merged into ${target?.reference ?? intoId}`);
    toast.success(`${ref} merged into ${target?.reference ?? intoId}`);
  };

  const upsertUser = (u: AppUser) => {
    setUsers((prev) => (prev.some((p) => p.id === u.id) ? prev.map((p) => (p.id === u.id ? u : p)) : [u, ...prev]));
    log("USER_UPDATED", u.email, `Profile/role update applied to ${u.name} (${u.role})`);
  };

  const toggleUserStatus = (id: string) => {
    setUsers((prev) =>
      prev.map((u) => (u.id === id ? { ...u, status: u.status === "active" ? "disabled" : "active" } : u)),
    );
    const u = users.find((x) => x.id === id);
    log("USER_UPDATED", u?.email ?? id, `${u?.name ?? id} ${u?.status === "active" ? "disabled" : "enabled"}`);
  };

  const upsertDepartment = (d: Department) => {
    setDepartments((prev) => (prev.some((p) => p.id === d.id) ? prev.map((p) => (p.id === d.id ? d : p)) : [...prev, d]));
    log("SETTINGS_CHANGED", d.code, `Department configuration saved for ${d.name}`);
  };

  const updateProfile = (patch: Partial<AppUser>) => {
    if (!user) return;
    const next = { ...user, ...patch } as AppUser;
    persist(token, next);
    setUsers((prev) => prev.map((u) => (u.id === next.id ? next : u)));
    log("USER_UPDATED", next.email, "Own profile details updated");
  };

  const markNotification = (id: string, read: boolean) =>
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read } : n)));

  const markAllRead = () => setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));

  const pushNotification = (n: Omit<Notification, "id" | "at" | "read">) =>
    setNotifications((prev) => [
      { ...n, id: `ntf-live-${prev.length + 1}-${Math.random().toString(36).slice(2, 6)}`, at: new Date().toISOString(), read: false },
      ...prev,
    ]);

  const visibleComplaints = useMemo(() => {
    if (!user) return [];
    if (user.role === "citizen") return complaints.filter((c) => c.citizenId === user.id || c.citizenId === "cit-1");
    if (user.role === "officer")
      return complaints.filter((c) => c.officerId === user.id || c.departmentId === user.departmentId);
    return complaints;
  }, [complaints, user]);

  const myNotifications = useMemo(() => {
    if (!user) return [];
    return notifications.filter((n) => n.audience === "all" || n.audience === user.role);
  }, [notifications, user]);

  const value: AppState = {
    hydrated,
    token,
    user,
    theme,
    language,
    users,
    complaints,
    departments,
    notifications,
    auditLogs,
    signIn,
    signUp,
    signOut,
    setTheme: setThemeState,
    setLanguage,
    updateProfile,
    addComplaint,
    updateComplaintStatus,
    addRemark,
    assignComplaint,
    mergeComplaint,
    upsertUser,
    toggleUserStatus,
    upsertDepartment,
    markNotification,
    markAllRead,
    pushNotification,
    log,
    visibleComplaints,
    myNotifications,
    unreadCount: myNotifications.filter((n) => !n.read).length,
  };

  return <AppStateContext.Provider value={value}>{children}</AppStateContext.Provider>;
}

export function useApp() {
  const ctx = useContext(AppStateContext);
  if (!ctx) throw new Error("useApp must be used inside AppStateProvider");
  return ctx;
}

export function useRoleGuard(allowed: Role[]) {
  const { user } = useApp();
  return !!user && allowed.includes(user.role);
}

export { NOW };