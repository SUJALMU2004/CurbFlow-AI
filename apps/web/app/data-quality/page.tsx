import { DataQualityClient } from "@/components/data-quality/data-quality-client";
import { PageShell } from "@/components/layout/page-shell";

export const dynamic = "force-dynamic";

export default function DataQualityPage() {
  return (
    <PageShell
      title="Data Quality & Evidence Confidence"
      description="Track evidence confidence, validation status, and processing readiness."
    >
      <DataQualityClient />
    </PageShell>
  );
}

