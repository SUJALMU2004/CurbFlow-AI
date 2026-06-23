import { PageShell } from "@/components/layout/page-shell";
import { HotspotsClient } from "@/components/spatial/hotspots-client";

export const dynamic = "force-dynamic";

export default function HotspotsPage() {
  return (
    <PageShell
      title="Hotspot Intelligence"
      description="Rank junctions and road segments by parking-induced congestion impact."
    >
      <HotspotsClient />
    </PageShell>
  );
}
