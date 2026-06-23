"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Flame, Loader2, MapPinned, RefreshCw, Route, ShieldAlert, TableProperties } from "lucide-react";

import { MetricCard } from "@/components/cards/metric-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, ApiError } from "@/lib/api";
import type { CorridorListResponse, DatasetListItem, HotspotListResponse, PredictionListItem, SpatialGenerationResponse } from "@/lib/types";

function formatNumber(value: number | null | undefined): string {
  return (value ?? 0).toLocaleString();
}

function riskVariant(riskLevel: string) {
  if (riskLevel === "critical") {
    return "critical" as const;
  }
  if (riskLevel === "high") {
    return "warning" as const;
  }
  return "secondary" as const;
}

function chooseDefaultDataset(datasets: DatasetListItem[], currentId: string): string {
  if (currentId && datasets.some((dataset) => dataset.id === currentId)) {
    return currentId;
  }
  const spatialReady = datasets.find((dataset) => dataset.status === "spatial_ready");
  const processed = datasets.find((dataset) => dataset.status === "processed");
  return spatialReady?.id ?? processed?.id ?? datasets[0]?.id ?? "";
}

export function HotspotsClient() {
  const [datasets, setDatasets] = useState<DatasetListItem[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [riskLevel, setRiskLevel] = useState("");
  const [hotspots, setHotspots] = useState<HotspotListResponse | null>(null);
  const [corridors, setCorridors] = useState<CorridorListResponse | null>(null);
  const [predictionsByHotspot, setPredictionsByHotspot] = useState<Record<string, PredictionListItem>>({});
  const [generation, setGeneration] = useState<SpatialGenerationResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [message, setMessage] = useState<string | null>(null);

  const selectedDataset = useMemo(
    () => datasets.find((dataset) => dataset.id === selectedDatasetId) ?? null,
    [datasets, selectedDatasetId]
  );

  const loadDatasets = useCallback(async () => {
    const response = await api.listDatasets();
    setDatasets(response.items);
    setSelectedDatasetId((current) => chooseDefaultDataset(response.items, current));
  }, []);

  const loadHotspots = useCallback(async () => {
    setLoading(true);
    try {
      const [hotspotResponse, corridorResponse, predictionResponse] = await Promise.all([
        api.listHotspots({
          datasetId: selectedDatasetId || undefined,
          riskLevel: riskLevel || undefined,
          limit: 50
        }),
        api.listCorridors({
          datasetId: selectedDatasetId || undefined,
          riskLevel: riskLevel || undefined,
          limit: 10
        }),
        api.getPredictions({
          datasetId: selectedDatasetId || undefined,
          hotspotType: "junction",
          limit: 500
        }).catch(() => ({ items: [], total: 0, limit: 500, offset: 0 }))
      ]);
      setHotspots(hotspotResponse);
      setCorridors(corridorResponse);
      setPredictionsByHotspot(
        Object.fromEntries(predictionResponse.items.map((prediction) => [prediction.spatial_hotspot_id, prediction]))
      );
      setMessage(null);
    } catch (caught) {
      setHotspots(null);
      setCorridors(null);
      setMessage(caught instanceof ApiError ? caught.message : "Unable to load hotspot rankings.");
    } finally {
      setLoading(false);
    }
  }, [riskLevel, selectedDatasetId]);

  useEffect(() => {
    loadDatasets().catch((caught) => {
      setMessage(caught instanceof ApiError ? caught.message : "Unable to load datasets.");
      setLoading(false);
    });
  }, [loadDatasets]);

  useEffect(() => {
    loadHotspots();
  }, [loadHotspots]);

  async function handleGenerate() {
    if (!selectedDatasetId) {
      setMessage("Select a processed dataset before generating spatial intelligence.");
      return;
    }
    setGenerating(true);
    setMessage("Generating spatial intelligence from Phase 2 cleaned rows.");
    try {
      const response = await api.generateSpatialIntelligence(selectedDatasetId);
      setGeneration(response);
      setMessage(response.message);
      await loadDatasets();
      await loadHotspots();
    } catch (caught) {
      setMessage(caught instanceof ApiError ? caught.message : "Spatial generation failed.");
    } finally {
      setGenerating(false);
    }
  }

  const criticalCount = hotspots?.items.filter((item) => item.risk_level === "critical").length ?? generation?.critical_hotspots ?? 0;
  const highCount = hotspots?.items.filter((item) => item.risk_level === "high").length ?? generation?.high_hotspots ?? 0;

  return (
    <div className="flex flex-col gap-6">
      {message ? (
        <Alert className="border-amber-200 bg-amber-50">
          <AlertTitle>Spatial generation status</AlertTitle>
          <AlertDescription>{message}</AlertDescription>
        </Alert>
      ) : null}

      <Card>
        <CardHeader className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Flame className="h-5 w-5 text-primary" />
              Junction Hotspot Ranking
            </CardTitle>
            <p className="mt-2 text-sm text-muted-foreground">
              Generate or refresh aggregate spatial intelligence for the selected processed dataset.
            </p>
          </div>
          <Button onClick={handleGenerate} disabled={!selectedDatasetId || generating}>
            {generating ? <Loader2 className="animate-spin" /> : <RefreshCw />}
            {selectedDataset?.status === "spatial_ready" ? "Regenerate" : "Generate"}
          </Button>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 md:grid-cols-[minmax(0,1fr)_220px]">
            <select
              value={selectedDatasetId}
              onChange={(event) => setSelectedDatasetId(event.target.value)}
              className="h-10 rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <option value="">Select dataset</option>
              {datasets.map((dataset) => (
                <option key={dataset.id} value={dataset.id}>
                  {dataset.original_filename} - {dataset.status}
                </option>
              ))}
            </select>
            <select
              value={riskLevel}
              onChange={(event) => setRiskLevel(event.target.value)}
              className="h-10 rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <option value="">All risk levels</option>
              <option value="critical">Critical</option>
              <option value="high">High</option>
              <option value="moderate">Moderate</option>
              <option value="low">Low</option>
            </select>
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          title="Junction Hotspots"
          value={formatNumber(hotspots?.total ?? generation?.junction_hotspots)}
          description="Named junction groups with 20 or more records."
          icon={TableProperties}
          status={(hotspots?.total ?? 0) > 0 ? "success" : "neutral"}
        />
        <MetricCard
          title="Critical Zones"
          value={formatNumber(criticalCount)}
          description="Risk score above the critical threshold."
          icon={ShieldAlert}
          status={criticalCount > 0 ? "critical" : "neutral"}
        />
        <MetricCard
          title="High Zones"
          value={formatNumber(highCount)}
          description="High risk junctions needing field review."
          icon={Flame}
          status={highCount > 0 ? "warning" : "neutral"}
        />
        <MetricCard
          title="Corridors"
          value={formatNumber(corridors?.total ?? generation?.corridors)}
          description="Road corridors extracted from normalized location text."
          icon={Route}
          status={(corridors?.total ?? 0) > 0 ? "success" : "neutral"}
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Ranked Junction Hotspots</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Rank</TableHead>
                <TableHead>Junction</TableHead>
                <TableHead>Police Station</TableHead>
                <TableHead>Risk</TableHead>
                <TableHead>Records</TableHead>
                <TableHead>Active Days</TableHead>
                <TableHead>Latest PICS-F</TableHead>
                <TableHead>Predicted Peak</TableHead>
                <TableHead>Top Vehicle</TableHead>
                <TableHead>Action</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading ? (
                <TableRow>
                  <TableCell colSpan={10} className="h-24 text-center text-muted-foreground">
                    Loading hotspot rankings.
                  </TableCell>
                </TableRow>
              ) : (hotspots?.items.length ?? 0) === 0 ? (
                <TableRow>
                  <TableCell colSpan={10} className="h-24 text-center text-muted-foreground">
                    No junction hotspots generated yet.
                  </TableCell>
                </TableRow>
              ) : (
                hotspots?.items.map((hotspot, index) => {
                  const prediction = predictionsByHotspot[hotspot.id];
                  return (
                  <TableRow key={hotspot.id}>
                    <TableCell className="font-mono">{index + 1}</TableCell>
                    <TableCell>
                      <div className="font-medium">{hotspot.display_name}</div>
                      <div className="text-xs text-muted-foreground">{hotspot.hotspot_key}</div>
                    </TableCell>
                    <TableCell>{hotspot.police_station ?? "-"}</TableCell>
                    <TableCell>
                      <Badge variant={riskVariant(hotspot.risk_level)}>
                        {hotspot.risk_level} {hotspot.baseline_risk_score.toFixed(1)}
                      </Badge>
                    </TableCell>
                    <TableCell className="font-mono">{formatNumber(hotspot.total_records)}</TableCell>
                    <TableCell className="font-mono">{formatNumber(hotspot.active_days)}</TableCell>
                    <TableCell>
                      {prediction ? (
                        <Badge variant={riskVariant(prediction.predicted_risk_level)}>
                          {prediction.pics_f_score.toFixed(1)} {prediction.confidence_label}
                        </Badge>
                      ) : (
                        <span className="text-muted-foreground">No predictions generated yet.</span>
                      )}
                    </TableCell>
                    <TableCell>{prediction?.top_peak_window_label ?? "-"}</TableCell>
                    <TableCell>{hotspot.top_vehicle_types?.[0]?.type ?? "-"}</TableCell>
                    <TableCell>
                      <Button variant="outline" size="sm" asChild>
                        <Link href="/map">
                          <MapPinned />
                          Map
                        </Link>
                      </Button>
                    </TableCell>
                  </TableRow>
                  );
                })
              )}
            </TableBody>
          </Table>
        </CardContent>
      </Card>
    </div>
  );
}
