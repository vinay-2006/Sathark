import { Link, createFileRoute, useNavigate } from "@tanstack/react-router";
import { useMemo, useState } from "react";
import { ClipboardList, Filter } from "lucide-react";

import { PriorityBadge, StatusBadge } from "@/components/common/Badges";
import { DataTable, type Column } from "@/components/common/DataTable";
import { GlassCard, SectionHeading } from "@/components/common/GlassCard";
import { Button } from "@/components/ui/button";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";
import { useApp } from "@/lib/app-state";
import { relativeTime } from "@/lib/format";
import { CATEGORIES, STATUS_FLOW, type Complaint } from "@/lib/types";

export const Route = createFileRoute("/app/complaints/")({
  component: Page,
});

function Page() {
  const { visibleComplaints, user } = useApp();
  const navigate = useNavigate();
  const [status, setStatus] = useState("all");
  const [category, setCategory] = useState("all");

  const rows = useMemo(
    () =>
      visibleComplaints.filter(
        (c) => (status === "all" || c.status === status) && (category === "all" || c.category === category),
      ),
    [visibleComplaints, status, category],
  );

  const columns: Column<Complaint>[] = [
    {
      key: "reference",
      header: "Reference",
      render: (c) => <span className="font-mono text-xs">{c.reference}</span>,
      sortValue: (c) => c.reference,
      exportValue: (c) => c.reference,
    },
    {
      key: "title",
      header: "Complaint",
      render: (c) => (
        <div className="min-w-0">
          <p className="truncate text-sm font-medium">{c.title}</p>
          <p className="truncate text-xs text-muted-foreground">{c.address}</p>
        </div>
      ),
      sortValue: (c) => c.title,
      exportValue: (c) => c.title,
      className: "max-w-[320px]",
    },
    { key: "category", header: "Category", render: (c) => <span className="text-sm">{c.category}</span>, sortValue: (c) => c.category, exportValue: (c) => c.category },
    { key: "priority", header: "Priority", render: (c) => <PriorityBadge priority={c.priority} />, sortValue: (c) => c.priority, exportValue: (c) => c.priority },
    { key: "status", header: "Status", render: (c) => <StatusBadge status={c.status} />, sortValue: (c) => c.status, exportValue: (c) => c.status },
    {
      key: "updatedAt",
      header: "Last update",
      render: (c) => <span className="text-xs text-muted-foreground">{relativeTime(c.updatedAt)}</span>,
      sortValue: (c) => c.updatedAt,
      exportValue: (c) => c.updatedAt,
    },
  ];

  return (
    <div className="space-y-6">
      <SectionHeading
        eyebrow="Case history"
        title={user?.role === "citizen" ? "My complaints" : "All complaints"}
        description="Every grievance you can access, with AI category, priority and live status."
        actions={
          <Button asChild className="gap-2">
            <Link to="/app/complaints/new">
              <ClipboardList className="h-4 w-4" /> New complaint
            </Link>
          </Button>
        }
      />

      <GlassCard>
        <DataTable
          rows={rows}
          columns={columns}
          searchKeys={(c) => `${c.reference} ${c.title} ${c.description} ${c.address} ${c.ward}`}
          exportName="sathark-complaints"
          onRowClick={(c) => navigate({ to: "/app/complaints/$id", params: { id: c.id } })}
          toolbar={
            <div className="flex flex-wrap items-center gap-2">
              <span className="flex items-center gap-1.5 text-xs text-muted-foreground">
                <Filter className="h-3.5 w-3.5" /> Filters
              </span>
              <Select value={status} onValueChange={setStatus}>
                <SelectTrigger className="h-9 w-[150px]">
                  <SelectValue placeholder="Status" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All statuses</SelectItem>
                  {STATUS_FLOW.map((s) => (
                    <SelectItem key={s} value={s}>
                      {s.replace(/_/g, " ")}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
              <Select value={category} onValueChange={setCategory}>
                <SelectTrigger className="h-9 w-[160px]">
                  <SelectValue placeholder="Category" />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="all">All categories</SelectItem>
                  {CATEGORIES.map((c) => (
                    <SelectItem key={c} value={c}>
                      {c}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          }
        />
      </GlassCard>
    </div>
  );
}