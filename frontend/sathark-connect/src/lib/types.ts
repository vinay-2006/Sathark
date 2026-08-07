export type Role = "citizen" | "officer" | "admin";

export type ComplaintStatus =
  | "NEW"
  | "UNDER_REVIEW"
  | "ASSIGNED"
  | "IN_PROGRESS"
  | "RESOLVED"
  | "CLOSED";

export type Priority = "LOW" | "MEDIUM" | "HIGH" | "CRITICAL";

export const CATEGORIES = [
  "Roads",
  "Garbage",
  "Drainage",
  "Water Supply",
  "Electricity",
  "Water Leakage",
  "Streetlights",
  "Public Safety",
  "Flood",
  "Fire",
  "Fallen Trees",
  "Disaster",
  "Others",
] as const;
export type Category = (typeof CATEGORIES)[number];

export const EMERGENCY_TYPES = [
  "Fire",
  "Flood",
  "Accident",
  "Building Collapse",
  "Electrical Hazard",
] as const;
export type EmergencyType = (typeof EMERGENCY_TYPES)[number];

export const LANGUAGES = [
  { code: "en", label: "English", native: "English" },
  { code: "hi", label: "Hindi", native: "हिन्दी" },
  { code: "te", label: "Telugu", native: "తెలుగు" },
  { code: "ta", label: "Tamil", native: "தமிழ்" },
  { code: "kn", label: "Kannada", native: "ಕನ್ನಡ" },
  { code: "ml", label: "Malayalam", native: "മലയാളം" },
  { code: "mr", label: "Marathi", native: "मराठी" },
  { code: "bn", label: "Bengali", native: "বাংলা" },
] as const;
export type LanguageCode = (typeof LANGUAGES)[number]["code"];

export interface Department {
  id: string;
  name: string;
  code: string;
  head: string;
  email: string;
  phone: string;
  categories: Category[];
  officers: number;
  slaHours: number;
  active: boolean;
}

export interface AppUser {
  id: string;
  name: string;
  email: string;
  phone: string;
  role: Role;
  address?: string | undefined;
  departmentId?: string | undefined;
  designation?: string | undefined;
  ward?: string | undefined;
  status: "active" | "disabled";
  joinedAt: string;
  avatarSeed: string;
  resolved?: number | undefined;
  assigned?: number | undefined;
  avgResponseHours?: number | undefined;
  rating?: number | undefined;
}

export interface TimelineEvent {
  id: string;
  at: string;
  status: ComplaintStatus | "REMARK" | "ASSIGNMENT" | "MERGE" | "ESCALATION";
  title: string;
  note: string;
  actor: string;
}

export interface AiFactor {
  label: string;
  weight: number;
  detail: string;
}

export interface VisionDetection {
  label: string;
  confidence: number;
}

export interface Complaint {
  id: string;
  reference: string;
  title: string;
  description: string;
  originalLanguage: LanguageCode;
  translated: boolean;
  category: Category;
  aiCategoryConfidence: number;
  priority: Priority;
  status: ComplaintStatus;
  isEmergency: boolean;
  emergencyType?: EmergencyType | undefined;
  departmentId: string;
  officerId?: string | undefined;
  citizenId: string;
  citizenName: string;
  ward: string;
  address: string;
  lat: number;
  lng: number;
  createdAt: string;
  updatedAt: string;
  slaDueAt: string;
  resolvedAt?: string | undefined;
  images: string[];
  hasVoiceNote: boolean;
  voiceTranscript?: string | undefined;
  aiSummary: string;
  aiFactors: AiFactor[];
  visionDetections: VisionDetection[];
  duplicateOf?: string | undefined;
  duplicateScore?: number | undefined;
  upvotes: number;
  timeline: TimelineEvent[];
  remarks: { id: string; author: string; at: string; text: string }[];
}

export interface Notification {
  id: string;
  userId: string;
  audience: Role | "all";
  title: string;
  body: string;
  at: string;
  read: boolean;
  kind: "status" | "emergency" | "assignment" | "system" | "ai";
  complaintId?: string | undefined;
}

export interface AuditLog {
  id: string;
  at: string;
  actor: string;
  actorRole: Role;
  action:
    | "LOGIN"
    | "COMPLAINT_SUBMITTED"
    | "STATUS_UPDATED"
    | "ASSIGNMENT"
    | "INCIDENT_MERGE"
    | "RESOLUTION"
    | "USER_UPDATED"
    | "SETTINGS_CHANGED"
    | "EXPORT";
  target: string;
  ip: string;
  detail: string;
}

export const STATUS_FLOW: ComplaintStatus[] = [
  "NEW",
  "UNDER_REVIEW",
  "ASSIGNED",
  "IN_PROGRESS",
  "RESOLVED",
  "CLOSED",
];