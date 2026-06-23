import { DashboardOverview } from "@/components/dashboard/dashboard-overview";
import { PageShell } from "@/components/layout/page-shell";

export const dynamic = "force-dynamic";

export default function DashboardPage() {
  return (
    <PageShell
      title="CurbFlow AI Command Center"
      description="Predictive parking-induced congestion intelligence for targeted enforcement."
    >
      <DashboardOverview />
    </PageShell>
  );
}

