import {
  CATEGORIES,
  EMERGENCY_TYPES,
  LANGUAGES,
  STATUS_FLOW,
  type AppUser,
  type AuditLog,
  type Category,
  type Complaint,
  type ComplaintStatus,
  type Department,
  type EmergencyType,
  type LanguageCode,
  type Notification,
  type Priority,
  type TimelineEvent,
} from "../types";

/** Deterministic PRNG so SSR and client render identical mock data. */
function mulberry32(seed: number) {
  let a = seed;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const rnd = mulberry32(20260806);
const pick = <T,>(arr: readonly T[]): T => arr[Math.floor(rnd() * arr.length)]!;
const int = (min: number, max: number) => Math.floor(rnd() * (max - min + 1)) + min;

/** Fixed clock: keeps generated timestamps stable between server and browser. */
export const NOW = new Date("2026-08-06T12:00:00.000Z");
const HOUR = 3600_000;
const ago = (hours: number) => new Date(NOW.getTime() - hours * HOUR).toISOString();
const plus = (iso: string, hours: number) =>
  new Date(new Date(iso).getTime() + hours * HOUR).toISOString();

export const DEPARTMENTS: Department[] = [
  { name: "Roads & Infrastructure", code: "RDS", categories: ["Roads", "Fallen Trees"], slaHours: 72 },
  { name: "Sanitation & Waste", code: "SAN", categories: ["Garbage"], slaHours: 24 },
  { name: "Storm Water & Drainage", code: "DRN", categories: ["Drainage", "Water Leakage"], slaHours: 48 },
  { name: "Electricity & Lighting", code: "ELC", categories: ["Electricity", "Streetlights"], slaHours: 24 },
  { name: "Water Works", code: "WTR", categories: ["Water Supply"], slaHours: 36 },
  { name: "Disaster Management", code: "DSM", categories: ["Flood", "Fire", "Disaster"], slaHours: 4 },
  { name: "Public Safety & Police Liaison", code: "PSF", categories: ["Public Safety"], slaHours: 8 },
  { name: "Citizen Services Cell", code: "CSC", categories: ["Others"], slaHours: 96 },
].map((d, i) => ({
  id: `dept-${i + 1}`,
  name: d.name,
  code: d.code,
  categories: d.categories as Category[],
  slaHours: d.slaHours,
  head: [
    "K. Ramesh Babu",
    "Sunita Deshpande",
    "A. Krishnan",
    "Mohit Bansal",
    "Fatima Sheikh",
    "Col. V. Rao (Retd.)",
    "Priya Nambiar",
    "Arun Chatterjee",
  ][i]!,
  email: `${d.code.toLowerCase()}@sathark.gov.in`,
  phone: `+91 40 2${int(1000000, 9999999)}`,
  officers: 0,
  active: true,
}));

const WARDS = [
  "Ward 12 · Banjara Hills",
  "Ward 4 · Kukatpally",
  "Ward 21 · Madhapur",
  "Ward 8 · Begumpet",
  "Ward 17 · Ameerpet",
  "Ward 33 · LB Nagar",
  "Ward 29 · Gachibowli",
  "Ward 41 · Uppal",
  "Ward 6 · Secunderabad",
  "Ward 25 · Kondapur",
];

const STREETS = [
  "Road No. 12",
  "Main Bazaar Street",
  "Cyber Towers Junction",
  "Old Municipal Road",
  "Sardar Patel Marg",
  "Lake View Colony",
  "Sector 4 Service Lane",
  "Nehru Outer Ring Approach",
  "Gandhi Nagar 3rd Cross",
  "Industrial Estate Road",
];

const FIRST = ["Aarav","Diya","Rohan","Meera","Vikram","Ananya","Imran","Kavya","Suresh","Nithya","Rajesh","Pooja","Arjun","Lakshmi","Farhan","Sneha","Manoj","Divya","Karthik","Reshma"];
const LAST = ["Sharma","Reddy","Iyer","Patel","Naidu","Khan","Bose","Kulkarni","Rao","Menon","Verma","Gupta","Pillai","Joshi","Das"];
const name = () => `${pick(FIRST)} ${pick(LAST)}`;

export const OFFICERS: AppUser[] = Array.from({ length: 15 }, (_, i) => {
  const dept = DEPARTMENTS[i % DEPARTMENTS.length]!;
  const n = i === 0 ? "Ravi Shankar Menon" : name();
  return {
    id: `off-${i + 1}`,
    name: n,
    email: i === 0 ? "officer@sathark.in" : `${n.split(" ")[0]!.toLowerCase()}.${dept.code.toLowerCase()}@sathark.gov.in`,
    phone: `+91 9${int(100000000, 999999999)}`,
    role: "officer",
    departmentId: dept.id,
    designation: pick(["Junior Engineer", "Assistant Engineer", "Field Officer", "Zonal Supervisor", "Deputy Commissioner"]),
    ward: pick(WARDS),
    status: rnd() > 0.94 ? "disabled" : "active",
    joinedAt: ago(int(2000, 30000)),
    avatarSeed: `off${i}`,
    resolved: int(28, 190),
    assigned: int(3, 24),
    avgResponseHours: Number((rnd() * 10 + 1.4).toFixed(1)),
    rating: Number((rnd() * 1.4 + 3.6).toFixed(1)),
  };
});
DEPARTMENTS.forEach((d) => {
  d.officers = OFFICERS.filter((o) => o.departmentId === d.id).length;
});

export const CITIZENS: AppUser[] = Array.from({ length: 42 }, (_, i) => {
  const n = i === 0 ? "Ananya Sharma" : name();
  return {
    id: `cit-${i + 1}`,
    name: n,
    email: i === 0 ? "user@sathark.in" : `${n.split(" ")[0]!.toLowerCase()}${int(10, 99)}@gmail.com`,
    phone: `+91 8${int(100000000, 999999999)}`,
    role: "citizen" as const,
    address: `${int(1, 90)}-${int(1, 200)}, ${pick(STREETS)}, Hyderabad 5000${int(10, 99)}`,
    ward: pick(WARDS),
    status: rnd() > 0.96 ? ("disabled" as const) : ("active" as const),
    joinedAt: ago(int(200, 26000)),
    avatarSeed: `cit${i}`,
  };
});

export const ADMINS: AppUser[] = [
  {
    id: "adm-1",
    name: "Dr. Meenakshi Iyer",
    email: "admin@sathark.in",
    phone: "+91 9848012345",
    role: "admin",
    designation: "Commissioner · Smart Governance Cell",
    departmentId: "dept-8",
    ward: "City Command Centre",
    status: "active",
    joinedAt: ago(31000),
    avatarSeed: "adm1",
  },
  {
    id: "adm-2",
    name: "Harish Kalyan",
    email: "harish.admin@sathark.gov.in",
    phone: "+91 9848099771",
    role: "admin",
    designation: "System Administrator",
    departmentId: "dept-8",
    ward: "City Command Centre",
    status: "active",
    joinedAt: ago(9000),
    avatarSeed: "adm2",
  },
];

export const USERS: AppUser[] = [...CITIZENS, ...OFFICERS, ...ADMINS];

const TITLES: Record<string, string[]> = {
  Roads: ["Deep pothole cluster damaging two-wheelers", "Road cave-in after utility digging", "Unfinished road patch causing dust"],
  Garbage: ["Garbage bin overflowing for four days", "Illegal dumping behind vegetable market", "Missed door-to-door collection route"],
  Drainage: ["Open manhole without cover near school", "Storm drain choked with silt", "Sewage backflow into residential lane"],
  "Water Supply": ["No piped water since Tuesday morning", "Muddy water from municipal tap", "Low pressure across upper floors"],
  Electricity: ["Sparking distribution transformer", "Repeated voltage fluctuation damaging appliances", "Loose HT line over footpath"],
  "Water Leakage": ["Main pipeline leaking at junction", "Continuous leakage flooding footpath", "Valve chamber overflowing"],
  Streetlights: ["Entire stretch of streetlights dead", "Flickering pole light near bus stop", "Streetlight pole leaning dangerously"],
  "Public Safety": ["Unsafe abandoned building attracting antisocials", "Missing pedestrian barricade at flyover", "Stray dog pack near primary school"],
  Flood: ["Knee-deep waterlogging blocking arterial road", "Colony inundated after cloudburst", "Nala overflow entering ground floors"],
  Fire: ["Fire in scrap godown spreading fast", "Short-circuit fire in commercial complex", "Grass fire near fuel station"],
  "Fallen Trees": ["Large tree uprooted across carriageway", "Branch collapse on parked vehicles", "Leaning tree threatening power line"],
  Disaster: ["Partial building collapse after rain", "Boundary wall collapse near playground", "Landslip on hill road shoulder"],
  Others: ["Encroachment on public footpath", "Stagnant water breeding mosquitoes", "Damaged public toilet block"],
};

const DESCRIPTIONS = [
  "This has been reported by residents repeatedly and no field visit has happened so far. Children use this route to school every morning, so the risk is immediate. Requesting urgent inspection and permanent repair rather than a temporary patch.",
  "The problem worsens every evening during peak traffic. Local shopkeepers have put up makeshift warning signs but two accidents have already happened this week. Attaching photographs taken today.",
  "Situation started after last week's heavy rain and has continued since. Municipal helpline registered the call but no reference number was shared. Please assign a field officer at the earliest.",
  "Several households in the lane are affected. Elderly residents are unable to step out safely. We request a site visit today and a written timeline for the fix.",
];

const AI_SUMMARY_TEMPLATES = [
  "Citizen reports a recurring {cat} issue in {ward}. Vision model detected {vision} with high confidence; description mentions safety risk to pedestrians. {dup} SLA breach risk is {risk}. Recommended action: dispatch field inspection and schedule repair under {dept}.",
  "{cat} grievance localised to {ward}. Severity signals include repeated citizen reports in a 300 m radius and image evidence of {vision}. {dup} Priority derived as {prio} from combined text, vision and density signals. Route to {dept}.",
];

const VISION_CLASSES: Record<string, string[]> = {
  Roads: ["Pothole", "Cracked Asphalt"],
  Garbage: ["Garbage", "Waterlogging"],
  Drainage: ["Waterlogging", "Open Manhole"],
  "Water Supply": ["Waterlogging"],
  Electricity: ["Exposed Wiring"],
  "Water Leakage": ["Waterlogging", "Pipe Leak"],
  Streetlights: ["Dark Pole"],
  "Public Safety": ["Debris"],
  Flood: ["Flood", "Waterlogging"],
  Fire: ["Fire", "Smoke"],
  "Fallen Trees": ["Fallen Tree", "Debris"],
  Disaster: ["Debris", "Structural Damage"],
  Others: ["Debris"],
};

const IMG = (q: string, i: number) =>
  `https://images.unsplash.com/${q}?auto=format&fit=crop&w=1200&q=70&ixid=${i}`;
const IMAGE_POOL = [
  "photo-1515162816999-a0c47dc192f7",
  "photo-1587653263995-422546a7a569",
  "photo-1590496793929-36417d3117de",
  "photo-1509390144018-eeaf65052242",
  "photo-1518709268805-4e9042af2176",
  "photo-1504328345606-18bbc8c9d7d1",
  "photo-1516571748831-5d81767b788d",
  "photo-1573883431205-98b5f10aaedb",
];

function factorsFor(priority: Priority, isEmergency: boolean, cat: Category): Complaint["aiFactors"] {
  const base = isEmergency ? 0.32 : priority === "CRITICAL" ? 0.26 : priority === "HIGH" ? 0.2 : 0.1;
  return [
    { label: "Emergency indicator", weight: Number((base + rnd() * 0.1).toFixed(2)), detail: isEmergency ? "SOS channel with confirmed hold-to-send" : "No emergency keywords detected in text" },
    { label: "Complaint frequency", weight: Number((rnd() * 0.22 + 0.06).toFixed(2)), detail: `${int(2, 14)} similar reports in this ward over 30 days` },
    { label: "Vision confidence", weight: Number((rnd() * 0.24 + 0.1).toFixed(2)), detail: `${VISION_CLASSES[cat]?.[0] ?? "Debris"} detected at ${int(78, 97)}% confidence` },
    { label: "Geographic density", weight: Number((rnd() * 0.2 + 0.05).toFixed(2)), detail: `${int(3, 19)} open incidents within 500 m` },
    { label: "Time elapsed", weight: Number((rnd() * 0.18 + 0.04).toFixed(2)), detail: `${int(1, 96)} h since first report` },
    { label: "Severity score", weight: Number((rnd() * 0.26 + 0.12).toFixed(2)), detail: `Language severity model score ${(rnd() * 0.4 + 0.55).toFixed(2)}` },
  ];
}

function buildTimeline(status: ComplaintStatus, createdAt: string, officer?: AppUser, dept?: Department): TimelineEvent[] {
  const idx = STATUS_FLOW.indexOf(status);
  const events: TimelineEvent[] = [];
  const copy: Record<ComplaintStatus, { title: string; note: string; actor: string }> = {
    NEW: { title: "Complaint registered", note: "Received via citizen portal. AI triage queued.", actor: "SATHARK Intake" },
    UNDER_REVIEW: { title: "Under review", note: "AI categorisation and duplicate screening completed. Awaiting departmental routing.", actor: "AI Triage Engine" },
    ASSIGNED: { title: "Assigned to department", note: `Routed to ${dept?.name ?? "department"}${officer ? ` · ${officer.name}` : ""}.`, actor: "Control Room" },
    IN_PROGRESS: { title: "Work in progress", note: "Field team mobilised, material requisition raised.", actor: officer?.name ?? "Field Officer" },
    RESOLVED: { title: "Resolved", note: "Work completed and geo-tagged closure photograph uploaded.", actor: officer?.name ?? "Field Officer" },
    CLOSED: { title: "Closed", note: "Citizen confirmed resolution. Feedback recorded.", actor: "Quality Cell" },
  };
  for (let i = 0; i <= idx; i++) {
    const s = STATUS_FLOW[i]!;
    events.push({ id: `${createdAt}-${i}`, at: plus(createdAt, i * int(3, 20)), status: s, ...copy[s] });
  }
  return events;
}

function makeComplaint(i: number, forceEmergency: boolean): Complaint {
  const isEmergency = forceEmergency;
  const category: Category = isEmergency
    ? (pick(["Fire", "Flood", "Disaster", "Public Safety", "Electricity"]) as Category)
    : pick(CATEGORIES.filter((c) => !["Fire", "Disaster"].includes(c)));
  const dept =
    DEPARTMENTS.find((d) => d.categories.includes(category)) ??
    DEPARTMENTS[DEPARTMENTS.length - 1]!;
  const status: ComplaintStatus = isEmergency
    ? pick(["NEW", "ASSIGNED", "IN_PROGRESS", "IN_PROGRESS", "RESOLVED", "CLOSED"])
    : pick(["NEW", "UNDER_REVIEW", "ASSIGNED", "IN_PROGRESS", "IN_PROGRESS", "RESOLVED", "RESOLVED", "CLOSED"]);
  const priority: Priority = isEmergency
    ? pick(["CRITICAL", "CRITICAL", "HIGH"])
    : pick(["LOW", "MEDIUM", "MEDIUM", "HIGH", "HIGH", "CRITICAL"]);
  const citizen = CITIZENS[int(0, CITIZENS.length - 1)]!;
  const deptOfficers = OFFICERS.filter((o) => o.departmentId === dept.id && o.status === "active");
  const officer = STATUS_FLOW.indexOf(status) >= 2 ? deptOfficers[int(0, Math.max(0, deptOfficers.length - 1))] : undefined;
  const createdAt = ago(int(1, 24 * 150));
  const timeline = buildTimeline(status, createdAt, officer, dept);
  const ward = pick(WARDS);
  const lang = pick(LANGUAGES).code as LanguageCode;
  const vision = (VISION_CLASSES[category] ?? ["Debris"]).map((label, k) => ({
    label,
    confidence: Number((0.96 - k * 0.13 - rnd() * 0.08).toFixed(2)),
  }));
  const duplicate = rnd() > 0.86;
  const imgCount = int(1, 3);
  const risk = priority === "CRITICAL" ? "high" : priority === "HIGH" ? "elevated" : "low";
  const summary = pick(AI_SUMMARY_TEMPLATES)
    .replaceAll("{cat}", category)
    .replaceAll("{ward}", ward)
    .replaceAll("{vision}", vision[0]!.label.toLowerCase())
    .replaceAll("{dept}", dept.name)
    .replaceAll("{prio}", priority)
    .replaceAll("{risk}", risk)
    .replaceAll(
      "{dup}",
      duplicate ? "A near-duplicate report was found and linked for merge review." : "No duplicate cluster found above the 0.86 similarity threshold.",
    );

  return {
    id: `cmp-${i + 1}`,
    reference: `${isEmergency ? "SOS" : "SAT"}-2026-${String(1000 + i)}`,
    title: pick(TITLES[category] ?? TITLES["Others"]!),
    description: pick(DESCRIPTIONS),
    originalLanguage: lang,
    translated: lang !== "en",
    category,
    aiCategoryConfidence: Number((rnd() * 0.16 + 0.82).toFixed(2)),
    priority,
    status,
    isEmergency,
    emergencyType: isEmergency ? (pick(EMERGENCY_TYPES) as EmergencyType) : undefined,
    departmentId: dept.id,
    officerId: officer?.id,
    citizenId: citizen.id,
    citizenName: citizen.name,
    ward,
    address: `${pick(STREETS)}, ${ward.split("· ")[1]}, Hyderabad`,
    lat: 17.385 + (rnd() - 0.5) * 0.24,
    lng: 78.4867 + (rnd() - 0.5) * 0.28,
    createdAt,
    updatedAt: timeline[timeline.length - 1]!.at,
    slaDueAt: plus(createdAt, dept.slaHours),
    resolvedAt: STATUS_FLOW.indexOf(status) >= 4 ? timeline[timeline.length - 1]!.at : undefined,
    images: Array.from({ length: imgCount }, (_, k) => IMG(IMAGE_POOL[(i + k) % IMAGE_POOL.length]!, i + k)),
    hasVoiceNote: rnd() > 0.55,
    voiceTranscript:
      rnd() > 0.55
        ? "Sir, this problem is here since many days. Please send someone from the department quickly, it is not safe for our children."
        : undefined,
    aiSummary: summary,
    aiFactors: factorsFor(priority, isEmergency, category),
    visionDetections: vision,
    duplicateOf: duplicate ? `cmp-${int(1, 100)}` : undefined,
    duplicateScore: duplicate ? Number((rnd() * 0.11 + 0.86).toFixed(2)) : undefined,
    upvotes: int(0, 148),
    timeline,
    remarks:
      STATUS_FLOW.indexOf(status) >= 3
        ? [
            {
              id: `rem-${i}-1`,
              author: officer?.name ?? "Field Officer",
              at: plus(createdAt, int(6, 40)),
              text: pick([
                "Site inspected. Material indent raised, work order issued to contractor.",
                "Temporary barricading done today, permanent repair scheduled this week.",
                "Coordinating with electricity wing before excavation can begin.",
              ]),
            },
          ]
        : [],
  };
}

export const COMPLAINTS: Complaint[] = [
  ...Array.from({ length: 100 }, (_, i) => makeComplaint(i, false)),
  ...Array.from({ length: 40 }, (_, i) => makeComplaint(100 + i, true)),
].sort((a, b) => (a.createdAt < b.createdAt ? 1 : -1));

export const NOTIFICATIONS: Notification[] = Array.from({ length: 200 }, (_, i) => {
  const c = COMPLAINTS[int(0, COMPLAINTS.length - 1)]!;
  const kind = pick(["status", "emergency", "assignment", "system", "ai"] as const);
  const audience: Notification["audience"] =
    kind === "assignment" ? "officer" : kind === "system" ? "admin" : pick(["citizen", "officer", "admin", "all"] as const);
  const map: Record<Notification["kind"], { title: string; body: string }> = {
    status: { title: `${c.reference} moved to ${c.status.replace("_", " ")}`, body: `Your ${c.category.toLowerCase()} complaint in ${c.ward} was updated by ${c.officerId ? "the assigned officer" : "the control room"}.` },
    emergency: { title: `CRITICAL · ${c.emergencyType ?? "Emergency"} reported`, body: `Emergency incident ${c.reference} registered at ${c.address}. Response team notified.` },
    assignment: { title: `New assignment · ${c.reference}`, body: `${c.category} incident in ${c.ward} assigned to you with ${c.priority} priority.` },
    system: { title: "System health check completed", body: "All services nominal. Vector index rebuilt for duplicate detection (pgvector, 12.4k embeddings)." },
    ai: { title: "AI triage suggestion available", body: `AI recommends escalating ${c.reference} — geographic density rose ${int(12, 60)}% in the last 24 h.` },
  };
  return {
    id: `ntf-${i + 1}`,
    userId: audience === "citizen" ? c.citizenId : audience === "officer" ? (c.officerId ?? "off-1") : "adm-1",
    audience,
    kind,
    title: map[kind].title,
    body: map[kind].body,
    at: ago(int(1, 2000)),
    read: rnd() > 0.42,
    complaintId: c.id,
  };
}).sort((a, b) => (a.at < b.at ? 1 : -1));

export const AUDIT_LOGS: AuditLog[] = Array.from({ length: 160 }, (_, i) => {
  const action = pick(["LOGIN","COMPLAINT_SUBMITTED","STATUS_UPDATED","ASSIGNMENT","INCIDENT_MERGE","RESOLUTION","USER_UPDATED","SETTINGS_CHANGED","EXPORT"] as const);
  const actorUser = pick(USERS);
  const c = COMPLAINTS[int(0, COMPLAINTS.length - 1)]!;
  const detail: Record<AuditLog["action"], string> = {
    LOGIN: `Successful password login · role ${actorUser.role}`,
    COMPLAINT_SUBMITTED: `Complaint ${c.reference} created with AI category ${c.category}`,
    STATUS_UPDATED: `${c.reference} status changed to ${c.status}`,
    ASSIGNMENT: `${c.reference} assigned to ${OFFICERS[int(0, 14)]!.name}`,
    INCIDENT_MERGE: `${c.reference} merged into ${COMPLAINTS[int(0, 99)]!.reference} (similarity 0.9${int(1, 8)})`,
    RESOLUTION: `${c.reference} marked resolved with closure evidence`,
    USER_UPDATED: `Role/permission update applied to ${pick(USERS).name}`,
    SETTINGS_CHANGED: `SLA threshold updated for ${pick(DEPARTMENTS).name}`,
    EXPORT: `${pick(["PDF", "CSV", "Excel"])} export generated for monthly report`,
  };
  return {
    id: `log-${i + 1}`,
    at: ago(int(1, 1400)),
    actor: actorUser.name,
    actorRole: actorUser.role,
    action,
    target: action === "LOGIN" || action === "SETTINGS_CHANGED" ? "system" : c.reference,
    ip: `10.${int(0, 40)}.${int(0, 255)}.${int(2, 250)}`,
    detail: detail[action],
  };
}).sort((a, b) => (a.at < b.at ? 1 : -1));