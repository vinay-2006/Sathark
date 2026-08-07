/**
 * Mock API layer.
 *
 * Every screen talks to the app only through these functions, so swapping the
 * bodies for `fetch("/api/...")` calls against a FastAPI/Node backend requires
 * no UI changes. Signatures and return shapes mirror the intended REST
 * contract (see `endpoint` comments).
 */
import {
  AUDIT_LOGS,
  COMPLAINTS,
  DEPARTMENTS,
  NOTIFICATIONS,
  USERS,
} from "./mock/seed";
import type {
  AppUser,
  AuditLog,
  Category,
  Complaint,
  Department,
  Notification,
  Role,
} from "./types";

export const DEMO_CREDENTIALS: { role: Role; email: string; password: string; label: string }[] = [
  { role: "citizen", email: "user@sathark.in", password: "User@123", label: "Citizen" },
  { role: "officer", email: "officer@sathark.in", password: "Officer@123", label: "Officer" },
  { role: "admin", email: "admin@sathark.in", password: "Admin@123", label: "Administrator" },
];

const latency = (ms = 260) => new Promise((r) => setTimeout(r, ms));

/** POST /auth/login -> { token, user } */
export async function login(email: string, password: string) {
  await latency(420);
  const cred = DEMO_CREDENTIALS.find(
    (c) => c.email.toLowerCase() === email.trim().toLowerCase() && c.password === password,
  );
  if (!cred) throw new Error("Invalid credentials. Use one of the demo accounts below.");
  const user = USERS.find((u) => u.email === cred.email)!;
  return { token: mockJwt(user), user };
}

/** POST /auth/register -> { token, user } */
export async function register(input: {
  name: string;
  email: string;
  password: string;
  phone: string;
  address: string;
}) {
  await latency(520);
  const user: AppUser = {
    id: `cit-new-${Date.now()}`,
    name: input.name,
    email: input.email,
    phone: input.phone,
    address: input.address,
    role: "citizen",
    ward: "Ward 12 · Banjara Hills",
    status: "active",
    joinedAt: new Date().toISOString(),
    avatarSeed: input.name,
  };
  return { token: mockJwt(user), user };
}

function mockJwt(user: AppUser) {
  const body = { sub: user.id, email: user.email, role: user.role, iss: "sathark", exp: 9999999999 };
  const b64 = (o: unknown) =>
    btoa(JSON.stringify(o)).replace(/=+$/, "").replace(/\+/g, "-").replace(/\//g, "_");
  return `${b64({ alg: "HS256", typ: "JWT" })}.${b64(body)}.sathark-demo-signature`;
}

/** GET /complaints */
export async function listComplaints() {
  await latency();
  return COMPLAINTS;
}
/** GET /users */
export async function listUsers(): Promise<AppUser[]> {
  await latency();
  return USERS;
}
/** GET /departments */
export async function listDepartments(): Promise<Department[]> {
  await latency();
  return DEPARTMENTS;
}
/** GET /notifications */
export async function listNotifications(): Promise<Notification[]> {
  await latency();
  return NOTIFICATIONS;
}
/** GET /audit-logs */
export async function listAuditLogs(): Promise<AuditLog[]> {
  await latency();
  return AUDIT_LOGS;
}

/** POST /ai/categorize */
export async function aiCategorize(text: string): Promise<{
  category: Category;
  confidence: number;
  alternatives: { category: Category; confidence: number }[];
  priority: Complaint["priority"];
  emergency: boolean;
  keywords: string[];
}> {
  await latency(900);
  const t = text.toLowerCase();
  const rules: { category: Category; words: string[] }[] = [
    { category: "Fire", words: ["fire", "smoke", "burn", "flame"] },
    { category: "Flood", words: ["flood", "waterlog", "inundat", "knee-deep", "rain water"] },
    { category: "Roads", words: ["pothole", "road", "asphalt", "cave-in", "speed breaker"] },
    { category: "Garbage", words: ["garbage", "trash", "dump", "waste", "bin"] },
    { category: "Drainage", words: ["drain", "manhole", "sewage", "nala"] },
    { category: "Water Leakage", words: ["leak", "pipeline", "burst"] },
    { category: "Water Supply", words: ["water supply", "tap", "no water", "muddy water"] },
    { category: "Electricity", words: ["transformer", "current", "voltage", "spark", "electric"] },
    { category: "Streetlights", words: ["streetlight", "street light", "pole light", "lamp"] },
    { category: "Fallen Trees", words: ["tree", "branch", "uprooted"] },
    { category: "Public Safety", words: ["unsafe", "stray", "theft", "harass", "accident"] },
  ];
  const hits = rules
    .map((r) => ({ category: r.category, score: r.words.filter((w) => t.includes(w)).length }))
    .filter((h) => h.score > 0)
    .sort((a, b) => b.score - a.score);
  const primary = hits[0]?.category ?? "Others";
  const emergency = ["fire", "collapse", "flood", "electrocut", "trapped", "urgent", "emergency"].some((w) =>
    t.includes(w),
  );
  const severity = ["danger", "child", "school", "accident", "injur", "unsafe", "days"].filter((w) =>
    t.includes(w),
  ).length;
  const priority: Complaint["priority"] = emergency
    ? "CRITICAL"
    : severity >= 2
      ? "HIGH"
      : severity === 1
        ? "MEDIUM"
        : "LOW";
  const confidence = Math.min(0.98, 0.62 + (hits[0]?.score ?? 0) * 0.12 + Math.min(t.length, 400) / 3000);
  return {
    category: primary,
    confidence: Number(confidence.toFixed(2)),
    alternatives: hits.slice(1, 4).map((h, i) => ({
      category: h.category,
      confidence: Number((confidence - 0.18 - i * 0.11).toFixed(2)),
    })),
    priority,
    emergency,
    keywords: rules
      .flatMap((r) => r.words)
      .filter((w) => t.includes(w))
      .slice(0, 6),
  };
}

/** POST /ai/duplicate-check */
export async function aiDuplicateCheck(text: string, category: Category) {
  await latency(700);
  const pool = COMPLAINTS.filter((c) => c.category === category).slice(0, 40);
  const tokens = new Set(text.toLowerCase().split(/\W+/).filter((w) => w.length > 3));
  return pool
    .map((c) => {
      const other = new Set(`${c.title} ${c.description}`.toLowerCase().split(/\W+/));
      let overlap = 0;
      tokens.forEach((tk) => {
        if (other.has(tk)) overlap++;
      });
      return { complaint: c, score: Number(Math.min(0.97, overlap / Math.max(6, tokens.size) + 0.42).toFixed(2)) };
    })
    .sort((a, b) => b.score - a.score)
    .slice(0, 3);
}

/** POST /ai/vision */
export async function aiVision(fileName: string) {
  await latency(1100);
  const n = fileName.toLowerCase();
  const classes = ["Pothole", "Garbage", "Flood", "Fire", "Fallen Tree", "Waterlogging"];
  const matched = classes.filter((c) => n.includes(c.toLowerCase().split(" ")[0]!));
  const primary = matched[0] ?? classes[Math.abs(hash(fileName)) % classes.length]!;
  return {
    detections: [
      { label: primary, confidence: 0.86 + (Math.abs(hash(fileName)) % 11) / 100 },
      { label: classes[(classes.indexOf(primary) + 2) % classes.length]!, confidence: 0.41 },
    ],
    caption: `Frame shows ${primary.toLowerCase()} occupying an estimated ${18 + (Math.abs(hash(fileName)) % 44)}% of the roadway surface.`,
  };
}

/** POST /ai/translate */
export async function aiTranslate(text: string) {
  await latency(800);
  return {
    translated: text,
    detectedLanguage: "auto",
    note: "Translated to English by the SATHARK multilingual pipeline (IndicTrans2 compatible).",
  };
}

/** POST /ai/transcribe (speech-to-text) */
export async function aiTranscribe(languageLabel: string) {
  await latency(600);
  return `Recorded voice note transcribed (${languageLabel}): there is a serious problem in our lane and nobody from the department has visited despite several calls. Please take action immediately.`;
}

function hash(s: string) {
  let h = 0;
  for (let i = 0; i < s.length; i++) h = (h << 5) - h + s.charCodeAt(i);
  return h;
}