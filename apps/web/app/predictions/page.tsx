import { PageShell } from "@/components/layout/page-shell";
import { PredictionIntelligenceClient } from "@/components/predictions/prediction-intelligence-client";

export default function PredictionsPage() {
  return (
    <PageShell
      title="Prediction Intelligence"
      description="Forecast next operational day parking-induced congestion risk across known junctions and hidden bottlenecks."
    >
      <PredictionIntelligenceClient />
    </PageShell>
  );
}
