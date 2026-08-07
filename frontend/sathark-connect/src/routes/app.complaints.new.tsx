import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useRef, useState } from "react";
import { motion } from "motion/react";
import {
  BrainCircuit,
  Camera,
  Check,
  Copy,
  Eye,
  Languages,
  Loader2,
  MapPin,
  Mic,
  Send,
  Sparkles,
  Square,
  Trash2,
} from "lucide-react";
import { toast } from "sonner";

import { Chip, PriorityBadge } from "@/components/common/Badges";
import { GlassCard, SectionHeading } from "@/components/common/GlassCard";
import { GeoMap } from "@/components/map/GeoMap";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Progress } from "@/components/ui/progress";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { Textarea } from "@/components/ui/textarea";
import * as api from "@/lib/api";
import { useApp } from "@/lib/app-state";
import { CATEGORIES, LANGUAGES, type Category, type Complaint, type LanguageCode, type Priority } from "@/lib/types";

export const Route = createFileRoute("/app/complaints/new")({
  component: Page,
});

const CENTER: [number, number] = [17.412, 78.443];

function Page() {
  const { user, departments, addComplaint, language } = useApp();
  const navigate = useNavigate();
  const fileRef = useRef<HTMLInputElement>(null);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [lang, setLang] = useState<LanguageCode>(language);
  const [address, setAddress] = useState(user?.address ?? "");
  const [ward, setWard] = useState(user?.ward ?? "Ward 12 · Banjara Hills");
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>({ lat: CENTER[0], lng: CENTER[1] });
  const [category, setCategory] = useState<Category | "">("");

  const [ai, setAi] = useState<Awaited<ReturnType<typeof api.aiCategorize>> | null>(null);
  const [aiBusy, setAiBusy] = useState(false);
  const [dupes, setDupes] = useState<Awaited<ReturnType<typeof api.aiDuplicateCheck>>>([]);
  const [vision, setVision] = useState<Awaited<ReturnType<typeof api.aiVision>> | null>(null);
  const [visionBusy, setVisionBusy] = useState(false);
  const [images, setImages] = useState<{ name: string; url: string }[]>([]);
  const [recording, setRecording] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [translating, setTranslating] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  const runAi = async () => {
    const text = `${title} ${description} ${transcript}`.trim();
    if (text.length < 12) {
      toast.error("Add a little more detail so the AI can classify it.");
      return;
    }
    setAiBusy(true);
    try {
      const res = await api.aiCategorize(text);
      setAi(res);
      setCategory(res.category);
      const d = await api.aiDuplicateCheck(text, res.category);
      setDupes(d.filter((x) => x.score > 0.55));
      toast.success(`AI classified this as ${res.category} · ${res.priority}`);
    } finally {
      setAiBusy(false);
    }
  };

  const onFiles = async (files: FileList | null) => {
    if (!files?.length) return;
    const added = Array.from(files).slice(0, 4).map((f) => ({ name: f.name, url: URL.createObjectURL(f) }));
    setImages((prev) => [...prev, ...added].slice(0, 4));
    setVisionBusy(true);
    try {
      setVision(await api.aiVision(added[0]!.name));
    } finally {
      setVisionBusy(false);
    }
  };

  const toggleRecording = async () => {
    if (recording) {
      setRecording(false);
      const label = LANGUAGES.find((l) => l.code === lang)?.label ?? "English";
      const text = await api.aiTranscribe(label);
      setTranscript(text);
      toast.success("Voice note transcribed");
      return;
    }
    setRecording(true);
    toast.info("Recording voice note… tap stop when done.");
  };

  const translate = async () => {
    if (!description.trim()) return;
    setTranslating(true);
    try {
      const res = await api.aiTranslate(description);
      toast.success(res.note);
    } finally {
      setTranslating(false);
    }
  };

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    if (!category) {
      toast.error("Run AI categorisation or pick a category first.");
      return;
    }
    setSubmitting(true);
    const now = new Date();
    const priority: Priority = ai?.priority ?? "MEDIUM";
    const dept = departments.find((d) => d.categories.includes(category)) ?? departments[0]!;
    const id = `cmp-live-${now.getTime()}`;
    const complaint: Complaint = {
      id,
      reference: `SAT-2026-${String(now.getTime()).slice(-4)}`,
      title: title.trim(),
      description: description.trim(),
      originalLanguage: lang,
      translated: lang !== "en",
      category,
      aiCategoryConfidence: ai?.confidence ?? 0.72,
      priority,
      status: "NEW",
      isEmergency: false,
      departmentId: dept.id,
      citizenId: user.id,
      citizenName: user.name,
      ward,
      address: address || ward,
      lat: coords?.lat ?? CENTER[0],
      lng: coords?.lng ?? CENTER[1],
      createdAt: now.toISOString(),
      updatedAt: now.toISOString(),
      slaDueAt: new Date(now.getTime() + dept.slaHours * 3600000).toISOString(),
      images: images.map((i) => i.url),
      hasVoiceNote: Boolean(transcript),
      voiceTranscript: transcript || undefined,
      aiSummary:
        vision?.caption ??
        `Citizen-reported ${category.toLowerCase()} issue at ${address || ward}. AI priority ${priority} based on submitted description${transcript ? " and voice note" : ""}.`,
      aiFactors: [
        { label: "Severity language", weight: 0.34, detail: ai?.keywords.length ? `Signals: ${ai.keywords.join(", ")}` : "Neutral descriptive language" },
        { label: "Category risk profile", weight: 0.28, detail: `${category} issues average ${dept.slaHours}h SLA in ${dept.name}` },
        { label: "Location sensitivity", weight: 0.22, detail: `${ward} density and prior report history` },
        { label: "Evidence quality", weight: 0.16, detail: images.length ? `${images.length} image(s) analysed by vision model` : "No photographic evidence attached" },
      ],
      visionDetections: vision?.detections ?? [],
      upvotes: 0,
      timeline: [
        {
          id: `tl-${id}`,
          at: now.toISOString(),
          status: "NEW",
          title: "Complaint registered",
          note: `Auto-routed to ${dept.name} with AI category ${category} (${Math.round((ai?.confidence ?? 0.72) * 100)}% confidence).`,
          actor: user.name,
        },
      ],
      remarks: [],
    };
    addComplaint(complaint);
    toast.success(`${complaint.reference} registered`);
    setSubmitting(false);
    navigate({ to: "/app/complaints/$id", params: { id } });
  };

  return (
    <form onSubmit={submit} className="space-y-6">
      <SectionHeading
        eyebrow="Register grievance"
        title="New complaint"
        description="Describe the issue in any supported language, attach photo or voice evidence and pin the exact location. AI handles categorisation and routing."
      />

      <div className="grid gap-4 xl:grid-cols-3">
        <div className="space-y-4 xl:col-span-2">
          <GlassCard className="space-y-4">
            <div className="space-y-1.5">
              <Label htmlFor="title">Complaint title</Label>
              <Input
                id="title"
                required
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="Deep pothole near school gate on Road No. 12"
              />
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label>Language of submission</Label>
                <Select value={lang} onValueChange={(v) => setLang(v as LanguageCode)}>
                  <SelectTrigger>
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {LANGUAGES.map((l) => (
                      <SelectItem key={l.code} value={l.code}>
                        {l.label} · {l.native}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
              <div className="space-y-1.5">
                <Label>Category {ai ? <span className="text-primary">(AI suggested)</span> : null}</Label>
                <Select value={category} onValueChange={(v) => setCategory(v as Category)}>
                  <SelectTrigger>
                    <SelectValue placeholder="Run AI or select manually" />
                  </SelectTrigger>
                  <SelectContent>
                    {CATEGORIES.map((c) => (
                      <SelectItem key={c} value={c}>
                        {c}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </div>
            </div>
            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <Label htmlFor="description">Description</Label>
                <Button type="button" variant="ghost" size="sm" className="gap-1.5" onClick={translate} disabled={translating}>
                  {translating ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Languages className="h-3.5 w-3.5" />}
                  Translate to English
                </Button>
              </div>
              <Textarea
                id="description"
                required
                rows={6}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Explain what is wrong, since when, and who is affected. Mention landmarks so field teams can locate it quickly."
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button type="button" onClick={runAi} disabled={aiBusy} className="gap-2">
                {aiBusy ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
                {aiBusy ? "Analysing…" : "Run AI analysis"}
              </Button>
              <Button
                type="button"
                variant={recording ? "destructive" : "outline"}
                onClick={toggleRecording}
                className="gap-2"
              >
                {recording ? <Square className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                {recording ? "Stop recording" : "Record voice note"}
              </Button>
              <Button type="button" variant="outline" className="gap-2" onClick={() => fileRef.current?.click()}>
                <Camera className="h-4 w-4" /> Attach photos
              </Button>
              <input
                ref={fileRef}
                type="file"
                accept="image/*"
                multiple
                hidden
                onChange={(e) => onFiles(e.target.files)}
              />
            </div>

            {recording ? (
              <div className="flex items-center gap-3 rounded-2xl border border-emergency/30 bg-emergency/[0.06] p-3">
                <span className="animate-pulse-ring grid h-8 w-8 place-items-center rounded-full bg-emergency/15 text-emergency">
                  <Mic className="h-4 w-4" />
                </span>
                <p className="text-sm text-muted-foreground">Listening in {LANGUAGES.find((l) => l.code === lang)?.native}…</p>
              </div>
            ) : null}

            {transcript ? (
              <div className="rounded-2xl border border-border bg-muted/50 p-3">
                <p className="text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">Voice transcript</p>
                <p className="mt-1.5 text-sm">{transcript}</p>
              </div>
            ) : null}

            {images.length ? (
              <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
                {images.map((img) => (
                  <div key={img.url} className="group relative overflow-hidden rounded-xl border border-border">
                    <img src={img.url} alt={img.name} className="h-24 w-full object-cover" />
                    <button
                      type="button"
                      onClick={() => setImages((prev) => prev.filter((p) => p.url !== img.url))}
                      className="absolute right-1 top-1 rounded-md bg-background/85 p-1 text-muted-foreground hover:text-emergency"
                      aria-label="Remove image"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            ) : null}
          </GlassCard>

          <GlassCard>
            <SectionHeading eyebrow="Location" title="Pin the exact spot" description="Tap the map to drop a pin; the address field stays editable." />
            <div className="mt-4 grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <Label htmlFor="address">Address / landmark</Label>
                <Input id="address" value={address} onChange={(e) => setAddress(e.target.value)} placeholder="Near Ratnadeep, Road No. 12" />
              </div>
              <div className="space-y-1.5">
                <Label htmlFor="ward">Ward</Label>
                <Input id="ward" value={ward} onChange={(e) => setWard(e.target.value)} />
              </div>
            </div>
            <div className="mt-4">
              <GeoMap picker value={coords} onPick={setCoords} center={CENTER} zoom={13} height={340} />
            </div>
            <p className="mt-2 flex items-center gap-1.5 font-mono text-xs text-muted-foreground">
              <MapPin className="h-3.5 w-3.5 text-primary" />
              {coords ? `${coords.lat.toFixed(5)}, ${coords.lng.toFixed(5)}` : "No pin dropped"}
            </p>
          </GlassCard>
        </div>

        <div className="space-y-4">
          <GlassCard className="border-primary/20">
            <div className="flex items-center gap-2">
              <BrainCircuit className="h-4 w-4 text-primary" />
              <p className="text-sm font-semibold">AI triage</p>
            </div>
            {!ai ? (
              <p className="mt-3 text-sm text-muted-foreground">
                Run AI analysis to get category, priority prediction and duplicate detection before you submit.
              </p>
            ) : (
              <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="mt-4 space-y-4">
                <div className="flex items-center justify-between gap-2">
                  <Chip>
                    <Check className="h-3 w-3 text-success" /> {ai.category}
                  </Chip>
                  <PriorityBadge priority={ai.priority} />
                </div>
                <div>
                  <div className="flex items-baseline justify-between">
                    <p className="text-xs text-muted-foreground">Confidence</p>
                    <span className="font-mono text-xs">{Math.round(ai.confidence * 100)}%</span>
                  </div>
                  <Progress value={ai.confidence * 100} className="mt-1.5 h-1.5" />
                </div>
                {ai.alternatives.length ? (
                  <div>
                    <p className="text-xs text-muted-foreground">Alternative categories</p>
                    <div className="mt-1.5 flex flex-wrap gap-1.5">
                      {ai.alternatives.map((a) => (
                        <button
                          key={a.category}
                          type="button"
                          onClick={() => setCategory(a.category)}
                          className="rounded-full border border-border px-2.5 py-0.5 text-[11px] hover:border-primary/40 hover:text-primary"
                        >
                          {a.category} · {Math.round(Math.max(0.1, a.confidence) * 100)}%
                        </button>
                      ))}
                    </div>
                  </div>
                ) : null}
                {ai.emergency ? (
                  <p className="rounded-xl border border-emergency/30 bg-emergency/10 p-3 text-xs font-medium text-emergency">
                    Emergency language detected. Consider using the SOS channel for an immediate dispatch.
                  </p>
                ) : null}
              </motion.div>
            )}
          </GlassCard>

          <GlassCard>
            <div className="flex items-center gap-2">
              <Eye className="h-4 w-4 text-primary" />
              <p className="text-sm font-semibold">Vision analysis</p>
            </div>
            {visionBusy ? (
              <p className="mt-3 flex items-center gap-2 text-sm text-muted-foreground">
                <Loader2 className="h-4 w-4 animate-spin" /> Scanning attached image…
              </p>
            ) : vision ? (
              <div className="mt-3 space-y-3">
                <p className="text-sm text-foreground/90">{vision.caption}</p>
                {vision.detections.map((d) => (
                  <div key={d.label} className="flex items-center gap-3">
                    <span className="w-24 shrink-0 text-xs font-medium">{d.label}</span>
                    <Progress value={d.confidence * 100} className="h-1.5" />
                    <span className="w-9 shrink-0 text-right font-mono text-xs text-muted-foreground">
                      {Math.round(d.confidence * 100)}%
                    </span>
                  </div>
                ))}
              </div>
            ) : (
              <p className="mt-3 text-sm text-muted-foreground">Attach a photo and the vision model will label what it sees.</p>
            )}
          </GlassCard>

          {dupes.length ? (
            <GlassCard className="border-warning/30">
              <div className="flex items-center gap-2 text-warning">
                <Copy className="h-4 w-4" />
                <p className="text-sm font-semibold">Possible duplicates</p>
              </div>
              <div className="mt-3 space-y-2">
                {dupes.map((d) => (
                  <div key={d.complaint.id} className="rounded-xl border border-border bg-card/60 p-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-mono text-xs text-muted-foreground">{d.complaint.reference}</span>
                      <span className="font-mono text-xs text-warning">{Math.round(d.score * 100)}% match</span>
                    </div>
                    <p className="mt-1 truncate text-sm">{d.complaint.title}</p>
                  </div>
                ))}
              </div>
              <p className="mt-3 text-xs text-muted-foreground">
                You can still submit — the control room will merge duplicates and add your report as corroboration.
              </p>
            </GlassCard>
          ) : null}

          <Button type="submit" size="lg" className="w-full gap-2" disabled={submitting}>
            {submitting ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
            Submit complaint
          </Button>
        </div>
      </div>
    </form>
  );
}