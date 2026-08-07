import { useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { Building2, FileText, Search, ShieldAlert, UserRound } from "lucide-react";

import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
} from "@/components/ui/command";
import { useApp } from "@/lib/app-state";

export function GlobalSearch({ open, onOpenChange }: { open: boolean; onOpenChange: (v: boolean) => void }) {
  const { complaints, users, departments, user } = useApp();
  const navigate = useNavigate();
  const [query, setQuery] = useState("");

  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        onOpenChange(!open);
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [open, onOpenChange]);

  const q = query.trim().toLowerCase();
  const match = (s: string) => !q || s.toLowerCase().includes(q);

  const complaintHits = complaints
    .filter((c) => match(`${c.reference} ${c.title} ${c.category} ${c.ward} ${c.citizenName}`))
    .slice(0, 6);
  const incidentHits = complaints.filter((c) => c.isEmergency && match(`${c.reference} ${c.title}`)).slice(0, 4);
  const userHits = user?.role === "admin" ? users.filter((u) => match(`${u.name} ${u.email} ${u.role}`)).slice(0, 5) : [];
  const deptHits = departments.filter((d) => match(`${d.name} ${d.code} ${d.head}`)).slice(0, 4);

  const go = (to: string, params?: Record<string, string>) => {
    onOpenChange(false);
    setQuery("");
    navigate({ to, params: params as never });
  };

  return (
    <CommandDialog open={open} onOpenChange={onOpenChange}>
      <CommandInput
        value={query}
        onValueChange={setQuery}
        placeholder="Search complaints, incidents, users, departments, reports…"
      />
      <CommandList>
        <CommandEmpty>No matches found across the SATHARK index.</CommandEmpty>
        {complaintHits.length > 0 ? (
          <CommandGroup heading="Complaints">
            {complaintHits.map((c) => (
              <CommandItem key={c.id} value={`c-${c.reference}-${c.title}`} onSelect={() => go("/app/complaints/$id", { id: c.id })}>
                <Search className="h-4 w-4" />
                <span className="font-mono text-xs text-muted-foreground">{c.reference}</span>
                <span className="truncate">{c.title}</span>
              </CommandItem>
            ))}
          </CommandGroup>
        ) : null}
        {incidentHits.length > 0 ? (
          <CommandGroup heading="Emergency incidents">
            {incidentHits.map((c) => (
              <CommandItem key={`i-${c.id}`} value={`i-${c.reference}`} onSelect={() => go("/app/complaints/$id", { id: c.id })}>
                <ShieldAlert className="h-4 w-4 text-emergency" />
                <span className="font-mono text-xs text-muted-foreground">{c.reference}</span>
                <span className="truncate">{c.emergencyType ?? c.category}</span>
              </CommandItem>
            ))}
          </CommandGroup>
        ) : null}
        {userHits.length > 0 ? (
          <CommandGroup heading="People">
            {userHits.map((u) => (
              <CommandItem key={u.id} value={`u-${u.name}`} onSelect={() => go(u.role === "officer" ? "/app/officers" : "/app/users")}>
                <UserRound className="h-4 w-4" />
                <span>{u.name}</span>
                <span className="ml-auto text-xs text-muted-foreground">{u.role}</span>
              </CommandItem>
            ))}
          </CommandGroup>
        ) : null}
        {deptHits.length > 0 ? (
          <CommandGroup heading="Departments">
            {deptHits.map((d) => (
              <CommandItem key={d.id} value={`d-${d.name}`} onSelect={() => go("/app/departments")}>
                <Building2 className="h-4 w-4" />
                <span>{d.name}</span>
                <span className="ml-auto font-mono text-xs text-muted-foreground">{d.code}</span>
              </CommandItem>
            ))}
          </CommandGroup>
        ) : null}
        <CommandGroup heading="Reports">
          <CommandItem value="reports" onSelect={() => go("/app/reports")}>
            <FileText className="h-4 w-4" /> Open report builder & exports
          </CommandItem>
        </CommandGroup>
      </CommandList>
    </CommandDialog>
  );
}