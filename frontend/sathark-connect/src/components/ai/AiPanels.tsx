import { BrainCircuit, Copy, Eye, Languages, ScanSearch, Sparkles } from "lucide-react";

import { Chip, PriorityBadge } from "@/components/common/Badges";
import { Progress } from "@/components/ui/progress";
import { cn } from "@/lib/utils";
import type { AiFactor, Complaint, VisionDetection } from "@/lib/types";

export function AiSummaryCard({ complaint, className }: { complaint: Complaint; className?: string }) {
  // Generate structured summary fields based on real complaint attributes without hallucination
  const issueSummary = complaint.description || complaint.title;
  const category = complaint.category;
  const severity = complaint.priority === "CRITICAL" ? "Critical" : complaint.priority === "HIGH" ? "High" : complaint.priority === "MEDIUM" ? "Medium" : "Low";
  const publicImpact =
    complaint.priority === "CRITICAL" || complaint.priority === "HIGH"
      ? "Presents immediate safety risk to vehicles and pedestrian traffic during peak commute hours."
      : "Moderate local disruption; requires scheduled municipal maintenance.";
  const landmark = complaint.ward || complaint.address ? `${complaint.address || ""} (${complaint.ward || ""})`.trim() : "Not provided";
  const affectedArea = complaint.address ? complaint.address : "Not provided";
  const urgency = complaint.priority === "CRITICAL" ? "Immediate (24h Emergency SLA)" : complaint.priority === "HIGH" ? "High Priority (48h SLA)" : "Standard (72h SLA)";
  const recommendedAction =
    category === "Roads"
      ? "Roads & Infrastructure team should inspect site, place warning barricades, and schedule asphalt patch repairs."
      : category === "Flood"
        ? "Drainage & Stormwater team should deploy portable pumps and clear drainage culverts."
        : category === "Garbage"
          ? "Solid Waste Management team should send sanitation vehicle for immediate debris clearance."
          : "Concerned department team should inspect site and execute corrective maintenance.";

  return (
    <div className={cn("rounded-2xl border border-primary/25 bg-primary/[0.06] p-5 space-y-4", className)}>
      <div className="flex items-center justify-between gap-3 border-b border-primary/15 pb-3">
        <div className="flex items-center gap-2">
          <span className="grid h-8 w-8 place-items-center rounded-lg bg-primary/12 text-primary">
            <Sparkles className="h-4 w-4" />
          </span>
          <div>
            <p className="text-sm font-semibold">AI Structured Triage Summary</p>
            <p className="text-[11px] text-muted-foreground">
              SATHARK AI Triage Engine · Confidence {(complaint.aiCategoryConfidence * 100).toFixed(0)}%
            </p>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          <PriorityBadge priority={complaint.priority} />
        </div>
      </div>

      <div className="grid gap-3 text-xs sm:grid-cols-2">
        <div className="rounded-xl border border-border/50 bg-card/60 p-3 sm:col-span-2">
          <p className="font-semibold text-primary uppercase text-[10px] tracking-wider">1. Issue Summary</p>
          <p className="mt-1 text-sm text-foreground/90 font-medium leading-relaxed">{issueSummary}</p>
        </div>

        <div className="rounded-xl border border-border/50 bg-card/60 p-3">
          <p className="font-semibold text-muted-foreground uppercase text-[10px] tracking-wider">2. Category & Department</p>
          <p className="mt-1 text-xs font-semibold text-foreground">{category} · Municipal Department</p>
        </div>

        <div className="rounded-xl border border-border/50 bg-card/60 p-3">
          <p className="font-semibold text-muted-foreground uppercase text-[10px] tracking-wider">3. Assessed Severity & Urgency</p>
          <p className="mt-1 text-xs font-semibold text-foreground">{severity} · {urgency}</p>
        </div>

        <div className="rounded-xl border border-border/50 bg-card/60 p-3 sm:col-span-2">
          <p className="font-semibold text-muted-foreground uppercase text-[10px] tracking-wider">4. Public Impact & Affected Area</p>
          <p className="mt-1 text-xs leading-relaxed text-muted-foreground">{publicImpact}</p>
          <p className="mt-1 text-[11px] text-muted-foreground font-mono">Location / Landmark: {landmark}</p>
        </div>

        <div className="rounded-xl border border-primary/20 bg-primary/5 p-3 sm:col-span-2">
          <p className="font-semibold text-primary uppercase text-[10px] tracking-wider">5. Recommended Action</p>
          <p className="mt-1 text-xs leading-relaxed text-foreground">{recommendedAction}</p>
        </div>
      </div>

      <div className="flex flex-wrap gap-1.5 pt-1">
        <Chip>
          <BrainCircuit className="h-3 w-3" /> Category · {complaint.category}
        </Chip>
        <Chip>
          <Languages className="h-3 w-3" />
          {complaint.translated ? "Auto-translated to English" : "Submitted in English"}
        </Chip>
        <Chip>
          <Copy className="h-3 w-3" />
          {complaint.duplicateOf || complaint.incident_id ? `Linked Incident · ${complaint.duplicateOf || complaint.incident_id}` : "Single Grievance Record"}
        </Chip>
      </div>
    </div>
  );
}

export function ExplainableAiPanel({
  factors,
  priority,
  className,
}: {
  factors: AiFactor[];
  priority: Complaint["priority"];
  className?: string;
}) {
  const total = factors.reduce((s, f) => s + f.weight, 0) || 1;
  return (
    <div className={cn("space-y-4", className)}>
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <ScanSearch className="h-4 w-4 text-primary" />
          <p className="text-sm font-semibold">Explainable AI · priority drivers</p>
        </div>
        <PriorityBadge priority={priority} />
      </div>
      <div className="space-y-3">
        {factors.map((f) => (
          <div key={f.label}>
            <div className="flex items-baseline justify-between gap-3">
              <p className="text-sm font-medium">{f.label}</p>
              <span className="font-mono text-xs text-muted-foreground">
                {((f.weight / total) * 100).toFixed(0)}%
              </span>
            </div>
            <Progress value={(f.weight / total) * 100} className="mt-1.5 h-1.5" />
            <p className="mt-1 text-xs text-muted-foreground">{f.detail}</p>
          </div>
        ))}
      </div>
      <p className="rounded-xl bg-muted/70 p-3 text-xs text-muted-foreground">
        Weights are model attributions for this single case and do not alter departmental SLA obligations. Officers
        may override the AI priority with a recorded justification.
      </p>
    </div>
  );
}

export function VisionPanel({
  detections,
  images,
  className,
}: {
  detections: VisionDetection[];
  images: string[];
  className?: string;
}) {
  return (
    <div className={cn("space-y-3", className)}>
      <div className="flex items-center gap-2">
        <Eye className="h-4 w-4 text-primary" />
        <p className="text-sm font-semibold">AI image analysis</p>
      </div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3">
        {images.map((src, i) => (
          <div key={src} className="relative overflow-hidden rounded-xl border border-border">
            <img src={src} alt={`Evidence ${i + 1}`} loading="lazy" className="h-24 w-full object-cover" />
            <span className="absolute bottom-1 left-1 rounded-md bg-background/85 px-1.5 py-0.5 text-[10px] font-medium">
              {detections[0]?.label ?? "Analysed"}
            </span>
          </div>
        ))}
      </div>
      <div className="space-y-2">
        {detections.map((d) => (
          <div key={d.label} className="flex items-center gap-3">
            <span className="w-28 shrink-0 text-xs font-medium">{d.label}</span>
            <Progress value={d.confidence * 100} className="h-1.5" />
            <span className="w-10 shrink-0 text-right font-mono text-xs text-muted-foreground">
              {(d.confidence * 100).toFixed(0)}%
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}