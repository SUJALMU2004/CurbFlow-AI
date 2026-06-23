"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { CalendarClock, Database, FileText, Grid3X3, MapPinned, Route, Rows3, ShieldAlert, Signpost, Sparkles, TableProperties, Target } from "lucide-react";

import { MetricCard } from "@/components/cards/metric-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { api, ApiError } from "@/lib/api";
import type { OverviewResponse } from "@/lib/types";

const fallbackOverview: OverviewResponse = {
  total_records: 0,
  datasets_uploaded: 0,
  critical_hotspots: 0,
  high_hotspots: 0,
  junction_hotspots: 0,
  hidden_bottlenecks: 0,
  corridors: 0,
  predictions_ready: false,
  map_provider: "mappls",
  map_configured: false,
  dataset_status: "Not Uploaded",
  latest_dataset_status: "Not Uploaded",
  cleaned_records: 0,
  named_junction_records: 0,
  no_junction_records: 0,
  average_evidence_confidence: 0,
  prediction_status: "Not Generated",
  prediction_forecast_date: null,
  predicted_high_risk_zones: 0,
  predicted_critical_zones: 0,
  top_predicted_zone: null,
  average_prediction_confidence: 0,
  enforcement_plan_ready: false,
  enforcement_plan_status: "Not Generated",
  enforcement_plan_date: null,
  enforcement_recommended_zones: 0,
  enforcement_planning_units: 0,
  enforcement_top_police_station: null,
  enforcement_top_time_window: null,
  enforcement_average_eps: 0
};

export function DashboardOverview() {
  const [overview, setOverview] = useState<OverviewResponse>(fallbackOverview);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;

    async function loadOverview() {
      try {
        const response = await api.getOverview();
        if (mounted) {
          setOverview(response);
          setError(null);
        }
      } catch (caught) {
        if (mounted) {
          setError(caught instanceof ApiError ? caught.message : "Unable to load overview metrics.");
        }
      }
    }

    loadOverview();

    return () => {
      mounted = false;
    };
  }, []);

  return (
    <div className="flex flex-col gap-6">
      {error ? (
        <Alert className="border-amber-200 bg-amber-50">
          <AlertTitle>Using placeholder metrics</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
        <MetricCard
          title="Latest Status"
          value={overview.latest_dataset_status}
          description={`${overview.datasets_uploaded.toLocaleString()} persisted datasets.`}
          icon={Database}
          status={overview.datasets_uploaded > 0 ? "success" : "warning"}
        />
        <MetricCard
          title="Cleaned Records"
          value={overview.cleaned_records.toLocaleString()}
          description="Phase 2 enforcement rows ready for later analytics."
          icon={TableProperties}
          status={overview.cleaned_records > 0 ? "success" : "neutral"}
        />
        <MetricCard
          title="Junction Readiness"
          value={overview.junction_hotspots.toLocaleString()}
          description={`${overview.named_junction_records.toLocaleString()} cleaned named-junction records.`}
          icon={Signpost}
          status={overview.junction_hotspots > 0 ? "success" : "neutral"}
        />
        <MetricCard
          title="Hidden Bottlenecks"
          value={overview.hidden_bottlenecks.toLocaleString()}
          description={`${overview.no_junction_records.toLocaleString()} no-junction records available for grids.`}
          icon={Grid3X3}
          status={overview.hidden_bottlenecks > 0 ? "success" : "neutral"}
        />
        <MetricCard
          title="Critical Risk Zones"
          value={overview.critical_hotspots.toLocaleString()}
          description={`${overview.high_hotspots.toLocaleString()} high-risk zones from baseline scoring.`}
          icon={ShieldAlert}
          status={overview.critical_hotspots > 0 ? "critical" : overview.high_hotspots > 0 ? "warning" : "neutral"}
        />
        <MetricCard
          title="Map Status"
          value={overview.map_configured ? "Configured" : "Missing Key"}
          description={`${overview.corridors.toLocaleString()} corridors ready for Mappls overlays.`}
          icon={MapPinned}
          status={overview.map_configured ? "success" : "warning"}
        />
        <MetricCard
          title="Prediction Status"
          value={overview.predictions_ready ? "Generated" : "Not Generated"}
          description={overview.prediction_forecast_date ? `Forecast date ${overview.prediction_forecast_date}.` : "Open Predictions to generate the Phase 4 forecast."}
          icon={Sparkles}
          status={overview.predictions_ready ? "success" : "neutral"}
        />
        <MetricCard
          title="Predicted High-Risk Zones"
          value={(overview.predicted_high_risk_zones ?? 0).toLocaleString()}
          description={`${(overview.predicted_critical_zones ?? 0).toLocaleString()} predicted critical zones.`}
          icon={CalendarClock}
          status={(overview.predicted_critical_zones ?? 0) > 0 ? "critical" : (overview.predicted_high_risk_zones ?? 0) > 0 ? "warning" : "neutral"}
        />
        <MetricCard
          title="Top Predicted Zone"
          value={overview.top_predicted_zone ?? "Not Generated"}
          description={`Average confidence ${(overview.average_prediction_confidence ?? 0).toFixed(1)}%.`}
          icon={ShieldAlert}
          status={overview.top_predicted_zone ? "success" : "neutral"}
        />
        <MetricCard
          title="Enforcement Plan"
          value={overview.enforcement_plan_ready ? "Generated" : "Not Generated"}
          description={overview.enforcement_plan_date ? `Plan date ${overview.enforcement_plan_date}.` : "Open Planner after predictions are ready."}
          icon={Route}
          status={overview.enforcement_plan_ready ? "success" : "neutral"}
        />
        <MetricCard
          title="Recommended Zones"
          value={(overview.enforcement_recommended_zones ?? 0).toLocaleString()}
          description={`${(overview.enforcement_planning_units ?? 0).toLocaleString()} planning units.`}
          icon={Target}
          status={(overview.enforcement_recommended_zones ?? 0) > 0 ? "warning" : "neutral"}
        />
        <MetricCard
          title="Top Enforcement Window"
          value={overview.enforcement_top_time_window ?? "Not Generated"}
          description={overview.enforcement_top_police_station ?? `Average EPS ${(overview.enforcement_average_eps ?? 0).toFixed(1)}.`}
          icon={CalendarClock}
          status={overview.enforcement_top_time_window ? "success" : "neutral"}
        />
        <MetricCard
          title="Evaluation Report"
          value={overview.enforcement_plan_ready ? "Ready" : "Not Ready"}
          description={`${(overview.enforcement_recommended_zones ?? 0).toLocaleString()} selected zones, ${(overview.enforcement_planning_units ?? 0).toLocaleString()} planning units.`}
          icon={FileText}
          status={overview.enforcement_plan_ready ? "success" : "neutral"}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Data Intelligence Foundation</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap items-center justify-between gap-4">
          <p className="max-w-2xl text-sm leading-6 text-muted-foreground">
            The dashboard stays high-level: cleaned records, spatial readiness, risk-zone counts, and map status. Use Data Quality for processing controls and detailed charts.
          </p>
          <div className="flex flex-wrap gap-2">
            <Button variant="outline" asChild>
              <Link href="/map">
                <MapPinned />
                Map
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link href="/predictions">
                <Sparkles />
                Predictions
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link href="/planner">
                <Route />
                Planner
              </Link>
            </Button>
            <Button variant="outline" asChild>
              <Link href="/reports">
                <FileText />
                Evaluation Report
              </Link>
            </Button>
            <Button asChild>
              <Link href="/data-quality">
                <Rows3 />
                Data Quality
              </Link>
            </Button>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
