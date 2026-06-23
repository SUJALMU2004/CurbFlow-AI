import { Suspense } from "react";

import { PageShell } from "@/components/layout/page-shell";
import { MapplsMap } from "@/components/maps/mappls-map";

export const dynamic = "force-dynamic";

export default function MapPage() {
  return (
    <PageShell
      title="Spatial Intelligence Map"
      description="Visualize high-risk parking congestion zones across known junctions, hidden bottlenecks, and corridors."
    >
      <Suspense fallback={<div className="rounded-lg border bg-white p-6 text-sm text-muted-foreground">Loading map...</div>}>
        <MapplsMap />
      </Suspense>
    </PageShell>
  );
}
