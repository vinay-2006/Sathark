import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { motion } from "motion/react";
import { Eye, EyeOff, KeyRound, Loader2, LogIn, ShieldCheck } from "lucide-react";
import { toast } from "sonner";

import { BrandLock } from "@/components/brand/Logo";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { DEMO_CREDENTIALS } from "@/lib/api";
import { useApp } from "@/lib/app-state";

export const Route = createFileRoute("/login")({
  ssr: false,
  head: () => ({
    meta: [
      { title: "Sign in — SATHARK" },
      { name: "description", content: "Sign in to SATHARK as a citizen, municipal officer or administrator." },
      { property: "og:title", content: "Sign in — SATHARK" },
      { property: "og:description", content: "Role-based access to the SATHARK civic grievance command platform." },
    ],
  }),
  component: Page,
});

function Page() {
  const { signIn, user, hydrated } = useApp();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (hydrated && user) navigate({ to: "/app/dashboard", replace: true });
  }, [hydrated, user, navigate]);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const u = await signIn(email, password);
      toast.success(`Welcome back, ${u.name.split(" ")[0]}`);
      navigate({ to: "/app/dashboard", replace: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Sign-in failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="mesh-bg flex min-h-screen flex-col items-center justify-center gap-6 bg-background p-5">
      <BrandLock to="/" size="md" />
      <motion.form
        onSubmit={submit}
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.45, ease: [0.22, 1, 0.36, 1] }}
        className="glass-panel w-full max-w-md rounded-3xl p-7"
      >
        <div className="flex items-center gap-2 text-primary">
          <ShieldCheck className="h-4 w-4" />
          <p className="text-[11px] font-semibold uppercase tracking-[0.16em]">Secure JWT session</p>
        </div>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight">Sign in</h1>
        <p className="mt-1.5 text-sm text-muted-foreground">
          Your role decides what SATHARK shows you next — citizen desk, officer queue or admin console.
        </p>

        <div className="mt-6 space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="email">Email</Label>
            <Input
              id="email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@sathark.in"
            />
          </div>
          <div className="space-y-1.5">
            <Label htmlFor="password">Password</Label>
            <div className="relative">
              <Input
                id="password"
                type={show ? "text" : "password"}
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="pr-10"
              />
              <button
                type="button"
                onClick={() => setShow((v) => !v)}
                aria-label={show ? "Hide password" : "Show password"}
                className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1.5 text-muted-foreground hover:text-foreground"
              >
                {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
          </div>

          {error ? (
            <p className="rounded-xl border border-emergency/30 bg-emergency/10 p-3 text-xs font-medium text-emergency">
              {error}
            </p>
          ) : null}

          <Button type="submit" size="lg" className="w-full gap-2" disabled={busy}>
            {busy ? <Loader2 className="h-4 w-4 animate-spin" /> : <LogIn className="h-4 w-4" />}
            {busy ? "Verifying credentials…" : "Sign in"}
          </Button>
        </div>

        <div className="mt-6 rounded-2xl border border-border bg-muted/50 p-4">
          <p className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wide text-muted-foreground">
            <KeyRound className="h-3 w-3" /> Demo accounts
          </p>
          <div className="mt-3 space-y-2">
            {DEMO_CREDENTIALS.map((c) => (
              <button
                key={c.email}
                type="button"
                onClick={() => {
                  setEmail(c.email);
                  setPassword(c.password);
                  setError(null);
                }}
                className="flex w-full items-center justify-between gap-3 rounded-xl border border-border bg-background/70 px-3 py-2 text-left text-xs transition-colors hover:border-primary/40 hover:bg-primary/5"
              >
                <span className="font-semibold">{c.label}</span>
                <span className="truncate font-mono text-muted-foreground">
                  {c.email} · {c.password}
                </span>
              </button>
            ))}
          </div>
        </div>

        <p className="mt-5 text-center text-sm text-muted-foreground">
          New citizen?{" "}
          <Link to="/register" className="font-semibold text-primary hover:underline">
            Create an account
          </Link>
        </p>
      </motion.form>
    </div>
  );
}
