import { cn } from "@/lib/utils";
import type { ComplaintStatus, Priority } from "@/lib/types";

const statusStyles: Record<ComplaintStatus, string> = {
  NEW: "bg-primary/10 text-primary border-primary/25",
  UNDER_REVIEW: "bg-chart-2/15 text-chart-2 border-chart-2/30",
  ASSIGNED: "bg-accent text-accent-foreground border-primary/20",
  IN_PROGRESS: "bg-warning/15 text-warning border-warning/30",
  RESOLVED: "bg-success/15 text-success border-success/30",
  CLOSED: "bg-muted text-muted-foreground border-border",
};

const priorityStyles: Record<Priority, string> = {
  LOW: "bg-muted text-muted-foreground border-border",
  MEDIUM: "bg-chart-2/15 text-chart-2 border-chart-2/30",
  HIGH: "bg-warning/15 text-warning border-warning/35",
  CRITICAL: "bg-emergency/15 text-emergency border-emergency/35",
};

const base =
  "inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide whitespace-nowrap";

export function StatusBadge({ status, className }: { status: ComplaintStatus; className?: string }) {
  return <span className={cn(base, statusStyles[status], className)}>{status.replace(/_/g, " ")}</span>;
}

export function PriorityBadge({ priority, className }: { priority: Priority; className?: string }) {
  return (
    <span className={cn(base, priorityStyles[priority], className)}>
      {priority === "CRITICAL" ? <span className="h-1.5 w-1.5 rounded-full bg-emergency" /> : null}
      {priority}
    </span>
  );
}

export function Chip({ children, className }: { children: React.ReactNode; className?: string }) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-full border border-border bg-secondary/70 px-2.5 py-0.5 text-[11px] font-medium text-secondary-foreground",
        className,
      )}
    >
      {children}
    </span>
  );
}