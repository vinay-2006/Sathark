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
  switchDemoUser: (role: Role) => Promise<AppUser>;
  refetchData: () => Promise<void>;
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

  const refetchData = useCallback(async () => {
    try {
      const [fetchedComplaints, fetchedNotifications] = await Promise.all([
        api.listComplaints(),
        api.listNotifications(),
      ]);
      if (fetchedComplaints && fetchedComplaints.length > 0) {
        setComplaints(fetchedComplaints);
      }
      if (fetchedNotifications && fetchedNotifications.length > 0) {
        setNotifications(fetchedNotifications);
      }
    } catch (err) {
      console.warn("Refetch backend data warning:", err);
    }
  }, []);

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
    refetchData();
  }, [refetchData]);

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
    refetchData();
    log("LOGIN", "system", `Successful login · role ${res.user.role}`);
    return res.user;
  };

  const signUp = async (input: Parameters<typeof api.register>[0]) => {
    const res = await api.register(input);
    setUsers((prev) => [res.user, ...prev]);
    persist(res.token, res.user);
    refetchData();
    return res.user;
  };

  const signOut = () => {
    persist(null, null);
  };

  const switchDemoUser = async (role: Role) => {
    const cred = api.DEMO_CREDENTIALS.find((c) => c.role === role);
    if (!cred) throw new Error(`No credentials found for role ${role}`);
    toast.info(`Switching to ${cred.label} demo account...`);
    const res = await api.login(cred.email, cred.password);
    persist(res.token, res.user);
    await refetchData();
    toast.success(`Switched role to ${cred.label}`);
    return res.user;
  };

  const addComplaint = (c: Complaint) => {
    setComplaints((prev) => [c, ...prev]);
    log("COMPLAINT_SUBMITTED", c.reference, `Complaint ${c.reference} created`);
    refetchData();
  };

  const updateComplaintStatus = (id: string, status: ComplaintStatus, note: string) => {
    setComplaints((prev) =>
      prev.map((c) => (c.id === id ? { ...c, status, updatedAt: new Date().toISOString() } : c))
    );
    toast.success(`Status updated to ${status.replace("_", " ")}`);
    refetchData();
  };

  const addRemark = (id: string, text: string) => {
    setComplaints((prev) =>
      prev.map((c) =>
        c.id === id
          ? {
              ...c,
              remarks: [...c.remarks, { id: `rem-${Date.now()}`, author: user?.name ?? "Officer", at: new Date().toISOString(), text }],
            }
          : c
      )
    );
    toast.success("Remark added");
  };

  const assignComplaint = (id: string, officerId: string) => {
    setComplaints((prev) =>
      prev.map((c) => (c.id === id ? { ...c, officerId, status: "ASSIGNED" } : c))
    );
    toast.success("Officer assigned");
  };

  const mergeComplaint = (id: string, intoId: string) => {
    setComplaints((prev) =>
      prev.map((c) => (c.id === id ? { ...c, status: "CLOSED", duplicateOf: intoId } : c))
    );
    toast.success("Complaint merged");
  };

  const upsertUser = (u: AppUser) => {
    setUsers((prev) => (prev.some((p) => p.id === u.id) ? prev.map((p) => (p.id === u.id ? u : p)) : [u, ...prev]));
  };

  const toggleUserStatus = (id: string) => {
    setUsers((prev) =>
      prev.map((u) => (u.id === id ? { ...u, status: u.status === "active" ? "disabled" : "active" } : u))
    );
  };

  const upsertDepartment = (d: Department) => {
    setDepartments((prev) => (prev.some((p) => p.id === d.id) ? prev.map((p) => (p.id === d.id ? d : p)) : [...prev, d]));
  };

  const updateProfile = (patch: Partial<AppUser>) => {
    if (!user) return;
    const next = { ...user, ...patch } as AppUser;
    persist(token, next);
  };

  const markNotification = (id: string, read: boolean) =>
    setNotifications((prev) => prev.map((n) => (n.id === id ? { ...n, read } : n)));

  const markAllRead = () => setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));

  const pushNotification = (n: Omit<Notification, "id" | "at" | "read">) =>
    setNotifications((prev) => [
      { ...n, id: `ntf-live-${Date.now()}`, at: new Date().toISOString(), read: false },
      ...prev,
    ]);

  const visibleComplaints = useMemo(() => {
    if (!user) return [];
    if (user.role === "citizen") return complaints;
    return complaints;
  }, [complaints, user]);

  const myNotifications = useMemo(() => {
    if (!user) return [];
    return notifications;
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
    switchDemoUser,
    refetchData,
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