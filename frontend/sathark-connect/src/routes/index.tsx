import { Link, createFileRoute } from "@tanstack/react-router";
import { motion } from "motion/react";
import {
  Activity,
  ArrowRight,
  BarChart3,
  BrainCircuit,
  Camera,
  Languages,
  Map as MapIcon,
  Mic,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Users,
} from "lucide-react";

import heroImage from "@/assets/sathark-hero.jpg";
import { BrandLock, LogoMark } from "@/components/brand/Logo";
import { Chip } from "@/components/common/Badges";
import { Button } from "@/components/ui/button";
import { COMPLAINTS } from "@/lib/mock/seed";
import { kpis } from "@/lib/analytics";
import { compact } from "@/lib/format";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "SATHARK — AI Civic Grievance & Emergency Command Platform" },
      {
        name: "description",
        content:
          "Register civic complaints with voice, photo and map input, trigger emergency SOS, and let AI triage, route and track every case to resolution.",
      },
      { property: "og:title", content: "SATHARK — Smarter Grievances. Smarter Governance" },
      {
        property: "og:description",
        content:
          "AI-powered municipal complaint registration, emergency SOS response, live tracking and city-wide incident analytics.",
      },
    ],
  }),
  component: Index,
});

const FEATURES = [
  {
    icon: BrainCircuit,
    title: "AI triage & routing",
    body: "Complaint text is classified into 13 civic categories with a confidence score, then routed to the owning department automatically.",
  },
  {
    icon: Sparkles,
    title: "Explainable priority",
    body: "Every priority score ships with weighted drivers — severity language, repeat reports, location risk — so officers can audit or override it.",
  },
  {
    icon: Camera,
    title: "Vision analysis",
    body: "Uploaded photos are scanned for potholes, waterlogging, garbage, fire and fallen trees, with captions attached to the case file.",
  },
  {
    icon: Mic,
    title: "Voice complaints",
    body: "Citizens speak in their own language; speech-to-text transcribes it and attaches the audio note as evidence.",
  },
  {
    icon: Languages,
    title: "8 Indian languages",
    body: "Submissions in Hindi, Telugu, Tamil, Kannada, Malayalam, Marathi and Bengali are translated for officers, replies flow back translated.",
  },
  {
    icon: MapIcon,
    title: "Heatmaps & hotspots",
    body: "Ward-level heatmaps surface repeat-failure hotspots so budgets follow the streets that actually break.",
  },
];

const ROLES = [
  {
    icon: Users,
    role: "Citizen",
    points: ["Register complaints in seconds", "Hold-to-send emergency SOS", "Live status timeline & notifications"],
  },
  {
    icon: ShieldCheck,
    role: "Officer",
    points: ["Assigned case queue with SLA clocks", "Field updates, remarks & resolution proof", "Duplicate merge and escalation"],
  },
  {
    icon: BarChart3,
    role: "Administrator",
    points: ["City-wide analytics & department scorecards", "User, officer & department governance", "Immutable audit trail and exports"],
  },
];

function Index() {
  const stats = kpis(COMPLAINTS);

  return (
    <div className="mesh-bg min-h-screen bg-background">
      <header className="sticky top-0 z-40 border-b border-border/70 bg-background/70 backdrop-blur-2xl">
        <div className="mx-auto flex h-16 w-full max-w-6xl items-center justify-between gap-3 px-4 sm:px-6">
          <BrandLock to="/" size="sm" />
          <nav className="flex items-center gap-2">
            <Button asChild variant="ghost" size="sm">
              <Link to="/login">Sign in</Link>
            </Button>
            <Button asChild size="sm" className="gap-1.5">
              <Link to="/register">
                Register <ArrowRight className="h-3.5 w-3.5" />
              </Link>
            </Button>
          </nav>
        </div>
      </header>

      <main>
        <section className="mx-auto w-full max-w-6xl px-4 py-14 sm:px-6 sm:py-20">
          <div className="grid items-center gap-10 lg:grid-cols-2">
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            >
              <Chip className="mb-5">
                <Sparkles className="h-3 w-3 text-primary" /> AI-powered municipal command platform
              </Chip>
              <h1 className="text-4xl font-semibold leading-[1.08] tracking-tight text-foreground sm:text-5xl">
                Smarter Grievances.
                <br />
                <span className="brand-text">Smarter Governance.</span>
              </h1>
              <p className="mt-5 max-w-xl text-base leading-relaxed text-muted-foreground">
                SATHARK turns civic complaints and emergencies into a single, AI-triaged operating picture — from a
                citizen's voice note on a flooded lane to the control-room decision that clears it.
              </p>
              <div className="mt-7 flex flex-wrap gap-3">
                <Button asChild size="lg" className="gap-2">
                  <Link to="/register">
                    Register a complaint <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
                <Button asChild size="lg" variant="outline" className="gap-2 border-emergency/40 text-emergency hover:bg-emergency/10 hover:text-emergency">
                  <Link to="/login">
                    <ShieldAlert className="h-4 w-4" /> Emergency SOS
                  </Link>
                </Button>
              </div>
              <dl className="mt-9 grid max-w-lg grid-cols-3 gap-4">
                {[
                  { label: "Cases handled", value: compact(stats.total * 148) },
                  { label: "Resolution rate", value: `${stats.resolutionRate}%` },
                  { label: "Avg. closure", value: `${Math.round(stats.avgResolutionHours)}h` },
                ].map((s) => (
                  <div key={s.label} className="glass rounded-2xl p-3.5">
                    <dt className="text-[11px] uppercase tracking-wide text-muted-foreground">{s.label}</dt>
                    <dd className="mt-1 text-2xl font-semibold tracking-tight">{s.value}</dd>
                  </div>
                ))}
              </dl>
            </motion.div>

            <motion.div
              initial={{ opacity: 0, scale: 0.96 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.7, delay: 0.1, ease: [0.22, 1, 0.36, 1] }}
              className="glass-panel overflow-hidden rounded-3xl p-2"
            >
              <img
                src={heroImage}
                alt="Municipal emergency command centre with live city incident dashboards"
                width={1600}
                height={1008}
                className="h-full w-full rounded-2xl object-cover"
              />
            </motion.div>
          </div>
        </section>

        <section className="mx-auto w-full max-w-6xl px-4 py-12 sm:px-6">
          <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-primary">AI capabilities</p>
          <h2 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">
            Intelligence at every step of the grievance lifecycle
          </h2>
          <div className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f, i) => (
              <motion.div
                key={f.title}
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true, margin: "-60px" }}
                transition={{ duration: 0.45, delay: (i % 3) * 0.07 }}
                className="glass-panel card-hover p-5"
              >
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-primary/10 text-primary">
                  <f.icon className="h-5 w-5" />
                </span>
                <h3 className="mt-4 text-base font-semibold">{f.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{f.body}</p>
              </motion.div>
            ))}
          </div>
        </section>

        <section className="mx-auto w-full max-w-6xl px-4 py-12 sm:px-6">
          <p className="text-[11px] font-semibold uppercase tracking-[0.18em] text-primary">Built for three desks</p>
          <h2 className="mt-2 text-2xl font-semibold tracking-tight sm:text-3xl">One platform, role-aware from login</h2>
          <div className="mt-8 grid gap-4 lg:grid-cols-3">
            {ROLES.map((r) => (
              <div key={r.role} className="glass-panel card-hover p-6">
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-primary/10 text-primary">
                  <r.icon className="h-5 w-5" />
                </span>
                <h3 className="mt-4 text-lg font-semibold">{r.role}</h3>
                <ul className="mt-3 space-y-2 text-sm text-muted-foreground">
                  {r.points.map((p) => (
                    <li key={p} className="flex gap-2">
                      <Activity className="mt-0.5 h-3.5 w-3.5 shrink-0 text-primary" />
                      {p}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </section>

        <section className="mx-auto w-full max-w-6xl px-4 pb-20 pt-8 sm:px-6">
          <div className="glass-panel flex flex-wrap items-center justify-between gap-6 rounded-3xl p-8">
            <div className="flex items-center gap-4">
              <LogoMark size="lg" />
              <div>
                <h2 className="text-xl font-semibold tracking-tight">Ready to report something?</h2>
                <p className="mt-1 text-sm text-muted-foreground">
                  Demo accounts for citizen, officer and administrator are available on the sign-in screen.
                </p>
              </div>
            </div>
            <Button asChild size="lg" className="gap-2">
              <Link to="/login">
                Enter SATHARK <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        </section>
      </main>

      <footer className="border-t border-border px-6 py-6 text-center text-xs text-muted-foreground">
        SATHARK · Smarter Grievances. Smarter Governance — demonstration platform with simulated municipal data.
      </footer>
    </div>
  );
}
