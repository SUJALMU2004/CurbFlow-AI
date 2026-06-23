import { Suspense } from "react";

import { EnforcementPlannerClient } from "@/components/planner/enforcement-planner-client";
import { PageShell } from "@/components/layout/page-shell";

export default function PlannerPage() {
  return (
    <PageShell
      title="Enforcement Planner"
      description="Turn predicted parking-congestion risk into a time-windowed enforcement priority plan."
    >
      <Suspense fallback={<div className="rounded-lg border bg-white p-6 text-sm text-muted-foreground">Loading planner...</div>}>
        <EnforcementPlannerClient />
      </Suspense>
    </PageShell>
  );
}
