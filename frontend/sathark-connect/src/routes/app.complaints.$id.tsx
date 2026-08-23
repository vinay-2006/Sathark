import { createFileRoute, useParams } from "@tanstack/react-router";
import { useState } from "react";
import {
  ArrowUp,
  Building2,
  CalendarClock,
  Languages,
  MapPin,
  MessageSquarePlus,
  Mic,
  Send,
  Timer,
  UserRound,
} from "lucide-react";
import { toast } from "sonner";

import { AiSummaryCard, ExplainableAiPanel, VisionPanel } from "@/components/ai/AiPanels";
import { Chip, PriorityBadge, StatusBadge } from "@/components/common/Badges";
import { GlassCard, SectionHeading } from "@/components/common/GlassCard";
import { GeoMap } from "@/components/map/GeoMap";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import * as api from "@/lib/api";
import { toMapPoints } from "@/lib/analytics";
import { useApp } from "@/lib/app-state";
import { formatDateTime, relativeTime } from "@/lib/format";
import { BackLink } from "@/lib/route-helpers";
import { LANGUAGES, STATUS_FLOW, type ComplaintStatus } from "@/lib/types";

export const Route = createFileRoute("/app/complaints/$id")({
  component: Page,
});

function Page() {
  const { id } = useParams({ from: "/app/complaints/$id" });
  const { complaints, users, departments, user, updateComplaintStatus, addRemark, assignComplaint } = useApp();
  const [fetchedComplaint, setFetchedComplaint] = useState<any>(null);

  useEffect(() => {
    if (!complaints.find((c) => c.id === id)) {
      api.getComplaint(id).then((data) => {
        if (data) setFetchedComplaint(data);
      });
    }
  }, [id, complaints]);

  const complaint = complaints.find((c) => c.id === id) || fetchedComplaint;
  const [status, setStatus] = useState<ComplaintStatus | "">("");
  const [note, setNote] = useState("");
  const [remark, setRemark] = useState("");
  const [officer, setOfficer] = useState("");
  const [translated, setTranslated] = useState<string | null>(null);

  if (!complaint) {
    return (
      <div className="space-y-4">
        <BackLink to="/app/complaints" label="Back to complaints" />
        <GlassCard>
          <p className="text-sm text-muted-foreground">This complaint could not be found in your access scope.</p>
        </GlassCard>
      </div>
    );
  }

  const dept = departments.find((d) => d.id === complaint.departmentId);
  const assigned = users.find((u) => u.id === complaint.officerId);
  const canAct = user?.role === "officer" || user?.role === "admin";
  const overdue = !complaint.resolvedAt && new Date(complaint.slaDueAt) < new Date();

  return (
    <div className="space-y-6">
      <BackLink to="/app/complaints" label="Back to complaints" />

      <SectionHeading
        eyebrow={complaint.reference}
        title={complaint.title}
        description={`${complaint.category} · ${complaint.ward} · registered ${relativeTime(complaint.createdAt)}`}
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <PriorityBadge priority={complaint.priority} />
            <StatusBadge status={complaint.status} />
            {complaint.isEmergency ? (
              <Chip className="border-emergency/35 bg-emergency/10 text-emergency">{complaint.emergencyType}</Chip>
            ) : null}
          </div>
        }
      />

      <div className="grid gap-4 xl:grid-cols-3">
        <div className="space-y-4 xl:col-span-2">
          <GlassCard className="space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-sm font-semibold">Citizen report</p>
              <Button
                variant="ghost"
                size="sm"
                className="gap-1.5"
                onClick={async () => {
                  const res = await api.aiTranslate(complaint.description);
                  setTranslated(res.translated);
                  toast.success(res.note);
                }}
              >
                <Languages className="h-3.5 w-3.5" /> Translate
              </Button>
            </div>
            <p className="text-sm leading-relaxed text-foreground/90">{complaint.description}</p>
            {translated ? (
              <div className="rounded-2xl border border-primary/25 bg-primary/[0.06] p-3">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-primary">English translation</p>
                <p className="mt-1.5 text-sm">{translated}</p>
              </div>
            ) : null}
            {complaint.voiceTranscript ? (
              <div className="rounded-2xl border border-border bg-muted/50 p-3">
                <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
                  <Mic className="h-3.5 w-3.5" /> Voice note transcript ·{" "}
                  {LANGUAGES.find((l) => l.code === complaint.originalLanguage)?.label}
                </p>
                <p className="mt-1.5 text-sm">{complaint.voiceTranscript}</p>
              </div>
            ) : null}
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <Meta icon={UserRound} label="Citizen" value={complaint.citizenName} />
              <Meta icon={Building2} label="Department" value={dept?.name ?? "Unassigned"} />
              <Meta icon={UserRound} label="Officer" value={assigned?.name ?? "Unassigned"} />
              <Meta
                icon={Timer}
                label="SLA due"
                value={formatDateTime(complaint.slaDueAt)}
                tone={overdue ? "emergency" : undefined}
              />
            </div>
          </GlassCard>

          <AiSummaryCard complaint={complaint} />
          <ExplainableAiPanel factors={complaint.aiFactors} priority={complaint.priority} />
          {complaint.images.length || complaint.visionDetections.length ? (
            <VisionPanel detections={complaint.visionDetections} images={complaint.images} />
          ) : null}

          <GlassCard>
            <SectionHeading eyebrow="Audit trail" title="Case timeline" />
            <ol className="mt-4 space-y-4">
              {[...complaint.timeline].reverse().map((t) => (
                <li key={t.id} className="relative pl-6">
                  <span className="absolute left-0 top-1.5 h-2.5 w-2.5 rounded-full bg-primary ring-4 ring-primary/15" />
                  <span className="absolute left-[4.5px] top-5 h-[calc(100%_-_4px)] w-px bg-border" />
                  <div className="flex flex-wrap items-baseline justify-between gap-2">
                    <p className="text-sm font-semibold">{t.title}</p>
                    <span className="text-[11px] text-muted-foreground">{formatDateTime(t.at)}</span>
                  </div>
                  <p className="mt-0.5 text-sm text-muted-foreground">{t.note}</p>
                  <p className="mt-0.5 text-[11px] text-muted-foreground">by {t.actor}</p>
                </li>
              ))}
            </ol>
          </GlassCard>

          <GlassCard>
            <SectionHeading eyebrow="Collaboration" title={`Officer remarks (${complaint.remarks.length})`} />
            <div className="mt-4 space-y-2">
              {complaint.remarks.map((r) => (
                <div key={r.id} className="rounded-2xl border border-border bg-card/60 p-3">
                  <div className="flex items-baseline justify-between gap-2">
                    <p className="text-sm font-semibold">{r.author}</p>
                    <span className="text-[11px] text-muted-foreground">{relativeTime(r.at)}</span>
                  </div>
                  <p className="mt-1 text-sm text-muted-foreground">{r.text}</p>
                </div>
              ))}
              {complaint.remarks.length === 0 ? (
                <p className="text-sm text-muted-foreground">No remarks recorded on this case yet.</p>
              ) : null}
            </div>
            {canAct ? (
              <div className="mt-4 space-y-2">
                <Textarea rows={3} value={remark} onChange={(e) => setRemark(e.target.value)} placeholder="Add an internal remark for this case…" />
                <Button
                  size="sm"
                  className="gap-2"
                  disabled={!remark.trim()}
                  onClick={() => {
                    addRemark(complaint.id, remark.trim());
                    setRemark("");
                  }}
                >
                  <MessageSquarePlus className="h-4 w-4" /> Add remark
                </Button>
              </div>
            ) : null}
          </GlassCard>
        </div>

        <div className="space-y-4">
          <GlassCard>
            <p className="text-sm font-semibold">Location</p>
            <p className="mt-1 flex items-start gap-1.5 text-xs text-muted-foreground">
              <MapPin className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" /> {complaint.address}
            </p>
            <div className="mt-3">
              <GeoMap points={toMapPoints([complaint])} center={[complaint.lat, complaint.lng]} zoom={15} height={260} />
            </div>
          </GlassCard>

          {canAct ? (
            <GlassCard className="space-y-4">
              <p className="text-sm font-semibold">Case actions</p>
              <div className="space-y-1.5">
                <Label>Update status</Label>
                <Select value={status} onValueChange={(v) => setStatus(v as ComplaintStatus)}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select new status" />
                  </SelectTrigger>
                  <SelectContent>
                    {STATUS_FLOW.map((s) => (
                      <SelectItem key={s} value={s}>
                        {s.replace(/_/g, " ")}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <Textarea rows={3} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Resolution note shared with the citizen…" />
              <Button
                className="w-full gap-2"
                disabled={!status}
                onClick={() => {
                  if (!status) return;
                  updateComplaintStatus(complaint.id, status, note.trim());
                  setNote("");
                  setStatus("");
                }}
              >
                <Send className="h-4 w-4" /> Publish update
              </Button>

              {user?.role === "admin" ? (
                <div className="space-y-1.5 border-t border-border pt-4">
                  <Label>Reassign officer</Label>
                  <Select value={officer} onValueChange={setOfficer}>
                    <SelectTrigger>
                      <SelectValue placeholder="Select officer" />
                    </SelectTrigger>
                    <SelectContent>
                      {users
                        .filter((u) => u.role === "officer" && u.status === "active")
                        .map((u) => (
                          <SelectItem key={u.id} value={u.id}>
                            {u.name} · {departments.find((d) => d.id === u.departmentId)?.code ?? "—"}
                          </SelectItem>
                        ))}
                    </SelectContent>
                  </Select>
                  <Button
                    variant="outline"
                    className="mt-2 w-full"
                    disabled={!officer}
                    onClick={() => {
                      assignComplaint(complaint.id, officer);
                      setOfficer("");
                    }}
                  >
                    Assign
                  </Button>
                </div>
              ) : null}
            </GlassCard>
          ) : null}

          <GlassCard>
            <p className="text-sm font-semibold">Community signal</p>
            <div className="mt-3 flex items-center gap-3">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-primary/10 text-primary">
                <ArrowUp className="h-5 w-5" />
              </span>
              <div>
                <p className="text-xl font-semibold">{complaint.upvotes}</p>
                <p className="text-xs text-muted-foreground">citizens confirmed this issue</p>
              </div>
            </div>
            <p className="mt-3 flex items-center gap-1.5 text-xs text-muted-foreground">
              <CalendarClock className="h-3.5 w-3.5" /> Last updated {relativeTime(complaint.updatedAt)}
            </p>
          </GlassCard>
        </div>
      </div>
    </div>
  );
}

function Meta({
  icon: Icon,
  label,
  value,
  tone,
}: {
  icon: typeof UserRound;
  label: string;
  value: string;
  tone?: "emergency";
}) {
  return (
    <div className="rounded-xl border border-border bg-card/60 p-3">
      <p className="flex items-center gap-1.5 text-[11px] uppercase tracking-wide text-muted-foreground">
        <Icon className="h-3.5 w-3.5" /> {label}
      </p>
      <p className={`mt-1 truncate text-sm font-medium ${tone === "emergency" ? "text-emergency" : ""}`}>{value}</p>
    </div>
  );
}