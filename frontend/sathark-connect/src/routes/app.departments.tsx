import { createFileRoute } from "@tanstack/react-router";

import { PageHeader } from "@/lib/route-helpers";

export const Route = createFileRoute("/app/departments")({
  component: Page,
});

function Page() {
  return (
    <div className="space-y-6">
      <PageHeader title="Departments" subtitle="This SATHARK module is being built out." />
      <div className="glass-panel rounded-2xl p-8 text-sm text-muted-foreground">Module content coming next.</div>
    </div>
  );
}
