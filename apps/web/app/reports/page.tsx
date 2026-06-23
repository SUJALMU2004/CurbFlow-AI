import { Suspense } from "react";

import { PageShell } from "@/components/layout/page-shell";
import { EvaluationReportClient } from "@/components/reports/evaluation-report-client";

export const dynamic = "force-dynamic";

export default function ReportsPage() {
  return (
    <PageShell
      title="Evaluation Report"
      description="Export-ready decision-support summary across data quality, spatial intelligence, PICS-F predictions, and enforcement planning."
    >
      <Suspense fallback={<div className="rounded-lg border bg-white p-6 text-sm text-muted-foreground">Loading evaluation report...</div>}>
        <EvaluationReportClient />
      </Suspense>
    </PageShell>
  );
}
