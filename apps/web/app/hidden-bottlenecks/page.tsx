import { PageShell } from "@/components/layout/page-shell";
import { HiddenBottlenecksClient } from "@/components/spatial/hidden-bottlenecks-client";

export const dynamic = "force-dynamic";

export default function HiddenBottlenecksPage() {
  return (
    <PageShell
      title="Hidden Bottleneck Discovery"
      description="Discover high-risk non-junction road segments missed by traditional junction-based monitoring."
    >
      <HiddenBottlenecksClient />
    </PageShell>
  );
}
