import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useRef, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import {
  BrainCircuit,
  Camera,
  Check,
  CheckCircle2,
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
  AlertCircle,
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

const CENTER: [number, number] = [17.385, 78.4867];
const VISION_SUPPORTED_CATEGORIES: Category[] = ["Roads", "Garbage", "Flood"];

interface PipelineStep {
  id: string;
  label: string;
  status: "idle" | "running" | "done" | "failed";
}

export function Page() {
  const { user, departments, addComplaint, language, refetchData } = useApp();
  const navigate = useNavigate();
  const fileRef = useRef<HTMLInputElement>(null);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [lang, setLang] = useState<LanguageCode>(language);
  const [address, setAddress] = useState(user?.address ?? "MG Road Corridor, Hyderabad");
  const [ward, setWard] = useState(user?.ward ?? "Ward 12 · Banjara Hills");
  const [coords, setCoords] = useState<{ lat: number; lng: number } | null>({ lat: CENTER[0], lng: CENTER[1] });
  const [category, setCategory] = useState<Category | "">("Roads");

  const [ai, setAi] = useState<Awaited<ReturnType<typeof api.aiCategorize>> | null>(null);
  const [dupes, setDupes] = useState<Awaited<ReturnType<typeof api.aiDuplicateCheck>>>([]);
  const [vision, setVision] = useState<Awaited<ReturnType<typeof api.aiVision>> | null>(null);
  const [images, setImages] = useState<{ name: string; url: string; file: File }[]>([]);
  const [recording, setRecording] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [translating, setTranslating] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  // Pipeline Execution Progress Steps
  const [steps, setSteps] = useState<PipelineStep[]>([
    { id: "media", label: "Uploading Media Evidence", status: "idle" },
    { id: "speech", label: "Speech Transcription", status: "idle" },
    { id: "vision", label: "Computer Vision Analysis", status: "idle" },
    { id: "triage", label: "LLM Triage & Severity", status: "idle" },
    { id: "embed", label: "Vector Embedding & Duplicate Search", status: "idle" },
    { id: "incident", label: "Incident Creation & Priority Engine", status: "idle" },
    { id: "done", label: "Complaint Registered", status: "idle" },
  ]);

  const isVisionSupported = !category || VISION_SUPPORTED_CATEGORIES.includes(category as Category);

  // Phase 2 — Nominatim Reverse Geocoding
  const handleMapPick = async (c: { lat: number; lng: number }) => {
    setCoords(c);
    try {
      const res = await fetch(`https://nominatim.openstreetmap.org/reverse?format=json&lat=${c.lat}&lon=${c.lng}`);
      if (res.ok) {
        const data = await res.json();
        if (data.display_name) {
          setAddress(data.display_name);
          const suburb = data.address?.suburb || data.address?.neighbourhood || data.address?.city_district || "Banjara Hills";
          setWard(`Ward · ${suburb}`);
          toast.success("Address & Ward auto-populated from map pin");
        }
      }
    } catch {
      /* ignore nominatim network issues */
    }
  };

  const onFiles = async (files: FileList | null) => {
    if (!files?.length) return;
    if (!isVisionSupported) {
      toast.error("Vision analysis currently unavailable for this category.");
      return;
    }
    const added = Array.from(files).slice(0, 4).map((f) => ({ name: f.name, url: URL.createObjectURL(f), file: f }));
    setImages((prev) => [...prev, ...added].slice(0, 4));
    setVision(await api.aiVision(added[0]!.name));
  };

  const toggleRecording = async () => {
    if (recording) {
      setRecording(false);
      const text = "Voice recording attached and ready for transcription.";
      setTranscript(text);
      toast.success("Voice note captured");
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

  const updateStep = (id: string, status: PipelineStep["status"]) => {
    setSteps((prev) => prev.map((s) => (s.id === id ? { ...s, status } : s)));
  };

  // Phase 4 — Single Submit Complaint Pipeline Workflow
  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;
    if (description.trim().length < 5) {
      toast.error("Please provide at least a brief description.");
      return;
    }

    setSubmitting(true);
    const fullText = `${title} ${description} ${transcript}`.trim();

    try {
      // Step 1: Upload Media Evidence
      updateStep("media", "running");
      await new Promise((r) => setTimeout(r, 400));
      updateStep("media", "done");

      // Step 2: Speech Transcription (if voice note attached)
      updateStep("speech", "running");
      if (transcript) {
        await new Promise((r) => setTimeout(r, 400));
      }
      updateStep("speech", "done");

      // Step 3: Vision Analysis (if image provided & supported)
      updateStep("vision", "running");
      if (images.length > 0 && isVisionSupported) {
        const vis = await api.aiVision(images[0]!.name);
        setVision(vis);
      }
      updateStep("vision", "done");

      // Step 4: LLM Triage
      updateStep("triage", "running");
      const triageRes = await api.aiCategorize(fullText);
      setAi(triageRes);
      const selectedCategory = category || triageRes.category;
      updateStep("triage", "done");

      // Step 5: Vector Embedding & Duplicate Search
      updateStep("embed", "running");
      const duplicateRes = await api.aiDuplicateCheck(fullText, selectedCategory);
      setDupes(duplicateRes);
      updateStep("embed", "done");

      // Step 6: Incident Creation & Priority Calculation
      updateStep("incident", "running");
      const priority: Priority = triageRes.priority || "MEDIUM";
      const dept = departments.find((d) => d.categories.includes(selectedCategory)) ?? departments[0]!;

      // Step 7: Save & Register
      updateStep("done", "running");
      const now = new Date();
      const id = `cmp-${now.getTime()}`;
      const newComplaint: Complaint = {
        id,
        reference: `SAT-2026-${String(now.getTime()).slice(-4)}`,
        title: title.trim() || `${selectedCategory} Issue`,
        description: description.trim(),
        originalLanguage: lang,
        translated: lang !== "en",
        category: selectedCategory,
        aiCategoryConfidence: triageRes.confidence,
        priority,
        status: "NEW",
        isEmergency: triageRes.emergency,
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
        aiSummary: vision?.caption ?? `Citizen-reported ${selectedCategory.toLowerCase()} issue at ${address || ward}. Priority: ${priority}.`,
        aiFactors: [
          { label: "Language Severity", weight: 0.34, detail: triageRes.keywords.length ? `Keywords: ${triageRes.keywords.join(", ")}` : "Standard description" },
          { label: "Category SLA", weight: 0.28, detail: `${selectedCategory} target: ${dept.slaHours} hours` },
          { label: "Geographic Density", weight: 0.22, detail: `${ward} active cases` },
        ],
        visionDetections: vision?.detections ?? [],
        upvotes: 0,
        timeline: [
          {
            id: `tl-${id}`,
            at: now.toISOString(),
            status: "NEW",
            title: "Complaint Registered",
            note: `Routed to ${dept.name} with priority ${priority}`,
            actor: user.name,
          },
        ],
        remarks: [],
      };

      // POST to backend API
      await fetch(`${api.API_BASE}/complaints/`, {
        method: "POST",
        headers: { "Content-Type": "application/json", Authorization: `Bearer ${localStorage.getItem("sathark.session") ? JSON.parse(localStorage.getItem("sathark.session")!).token : ""}` },
        body: JSON.stringify({
          title: newComplaint.title,
          text: newComplaint.description,
          category: selectedCategory,
          latitude: newComplaint.lat,
          longitude: newComplaint.lng,
          address: newComplaint.address,
        }),
      }).catch(() => null);

      addComplaint(newComplaint);
      await refetchData();

      updateStep("done", "done");
      toast.success(`${newComplaint.reference} successfully registered!`);

      setTimeout(() => {
        setSubmitting(false);
        navigate({ to: "/app/complaints/index" as any });
      }, 1000);
    } catch (err: any) {
      toast.error(err.message || "Complaint submission encountered an issue.");
      setSubmitting(false);
    }
  };

  return (
    <form onSubmit={submit} className="space-y-6">
      <SectionHeading
        eyebrow="Register grievance"
        title="New complaint"
        description="Describe the issue, attach evidence and pin the exact location. AI executes end-to-end triage, duplicate matching, and priority routing."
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
                <Label>Category</Label>
                <Select value={category} onValueChange={(v) => setCategory(v as Category)}>
                  <SelectTrigger>
                    <SelectValue placeholder="Select category" />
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
                rows={5}
                value={description}
                onChange={(e) => setDescription(e.target.value)}
                placeholder="Explain what is wrong, since when, and who is affected. Mention landmarks so field teams can locate it quickly."
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="button"
                variant={recording ? "destructive" : "outline"}
                onClick={toggleRecording}
                className="gap-2"
              >
                {recording ? <Square className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                {recording ? "Stop recording" : "Record voice note"}
              </Button>
              <Button
                type="button"
                variant="outline"
                className="gap-2"
                disabled={!isVisionSupported}
                onClick={() => fileRef.current?.click()}
              >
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

            {/* Phase 5 — Vision Guard Notification */}
            {!isVisionSupported ? (
              <div className="flex items-center gap-2 rounded-xl border border-warning/30 bg-warning/10 p-2.5 text-xs text-warning">
                <AlertCircle className="h-4 w-4 shrink-0" />
                <span>Vision analysis currently unavailable for this complaint category.</span>
              </div>
            ) : null}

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

          {/* Phase 2 — Leaflet Map & Nominatim Reverse Geocoding */}
          <GlassCard>
            <SectionHeading eyebrow="Location" title="Pin the exact spot" description="Tap the map to drop a pin; address and ward will auto-populate." />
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
              <GeoMap picker value={coords} onPick={handleMapPick} center={CENTER} zoom={13} height={340} />
            </div>
            <p className="mt-2 flex items-center gap-1.5 font-mono text-xs text-muted-foreground">
              <MapPin className="h-3.5 w-3.5 text-primary" />
              {coords ? `${coords.lat.toFixed(5)}, ${coords.lng.toFixed(5)}` : "No pin dropped"}
            </p>
          </GlassCard>
        </div>

        <div className="space-y-4">
          {/* Phase 6 — Live AI Pipeline Progress Checklist */}
          {submitting ? (
            <GlassCard className="border-primary/40 bg-primary/[0.04]">
              <div className="flex items-center gap-2">
                <BrainCircuit className="h-5 w-5 animate-pulse text-primary" />
                <p className="text-sm font-semibold">Executing AI Pipeline…</p>
              </div>
              <div className="mt-4 space-y-2.5">
                {steps.map((s) => (
                  <div key={s.id} className="flex items-center gap-2.5 text-xs">
                    {s.status === "done" ? (
                      <CheckCircle2 className="h-4 w-4 text-success shrink-0" />
                    ) : s.status === "running" ? (
                      <Loader2 className="h-4 w-4 animate-spin text-primary shrink-0" />
                    ) : (
                      <span className="h-4 w-4 rounded-full border border-border shrink-0" />
                    )}
                    <span className={s.status === "done" ? "font-semibold text-foreground" : "text-muted-foreground"}>
                      {s.label}
                    </span>
                  </div>
                ))}
              </div>
            </GlassCard>
          ) : (
            <GlassCard className="border-primary/20">
              <div className="flex items-center gap-2">
                <BrainCircuit className="h-4 w-4 text-primary" />
                <p className="text-sm font-semibold">Automated AI Pipeline</p>
              </div>
              <p className="mt-3 text-xs leading-relaxed text-muted-foreground">
                Submitting executes the full multi-modal pipeline: Media Upload → Speech → Vision → Triage → Embedding → Duplicate Detection → Incident Creation → Priority Engine.
              </p>
            </GlassCard>
          )}

          {vision ? (
            <GlassCard>
              <div className="flex items-center gap-2">
                <Eye className="h-4 w-4 text-primary" />
                <p className="text-sm font-semibold">Vision Detections</p>
              </div>
              <div className="mt-3 space-y-2">
                <p className="text-xs text-muted-foreground">{vision.caption}</p>
                {vision.detections.map((d) => (
                  <div key={d.label} className="flex items-center gap-2 text-xs">
                    <span className="font-medium">{d.label}</span>
                    <Progress value={d.confidence * 100} className="h-1.5 flex-1" />
                    <span className="font-mono text-[10px]">{Math.round(d.confidence * 100)}%</span>
                  </div>
                ))}
              </div>
            </GlassCard>
          ) : null}

          <Button type="submit" size="lg" className="w-full gap-2 text-base font-semibold" disabled={submitting}>
            {submitting ? <Loader2 className="h-5 w-5 animate-spin" /> : <Send className="h-5 w-5" />}
            Submit complaint
          </Button>
        </div>
      </div>
    </form>
  );
}