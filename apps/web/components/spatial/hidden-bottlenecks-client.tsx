"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { Grid3X3, MapPinned, Radar, ShieldAlert, TimerReset } from "lucide-react";

import { MetricCard } from "@/components/cards/metric-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, ApiError } from "@/lib/api";
import type { DatasetListItem, HotspotListResponse, PredictionListItem } from "@/lib/types";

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
  return spatialReady?.id ?? datasets[0]?.id ?? "";
}

export function HiddenBottlenecksClient() {
  const [datasets, setDatasets] = useState<DatasetListItem[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [riskLevel, setRiskLevel] = useState("");
  const [bottlenecks, setBottlenecks] = useState<HotspotListResponse | null>(null);
  const [predictionsByHotspot, setPredictionsByHotspot] = useState<Record<string, PredictionListItem>>({});
  const [loading, setLoading] = useState(true);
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

  const loadBottlenecks = useCallback(async () => {
    setLoading(true);
    try {
      const [response, predictionResponse] = await Promise.all([
        api.listHiddenBottlenecks({
          datasetId: selectedDatasetId || undefined,
          riskLevel: riskLevel || undefined,
          limit: 50
        }),
        api.getPredictions({
          datasetId: selectedDatasetId || undefined,
          hotspotType: "hidden_grid",
          limit: 500
        }).catch(() => ({ items: [], total: 0, limit: 500, offset: 0 }))
      ]);
      setBottlenecks(response);
      setPredictionsByHotspot(
        Object.fromEntries(predictionResponse.items.map((prediction) => [prediction.spatial_hotspot_id, prediction]))
      );
      setMessage(null);
    } catch (caught) {
      setBottlenecks(null);
      setMessage(caught instanceof ApiError ? caught.message : "Unable to load hidden bottlenecks.");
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
    loadBottlenecks();
  }, [loadBottlenecks]);

  const criticalCount = bottlenecks?.items.filter((item) => item.risk_level === "critical").length ?? 0;
  const averageActiveDays =
    bottlenecks?.items.length
      ? bottlenecks.items.reduce((sum, item) => sum + item.active_days, 0) / bottlenecks.items.length
      : 0;

  return (
    <div className="flex flex-col gap-6">
      {message ? (
        <Alert className="border-amber-200 bg-amber-50">
          <AlertTitle>Hidden bottleneck status</AlertTitle>
          <AlertDescription>{message}</AlertDescription>
        </Alert>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Radar className="h-5 w-5 text-primary" />
            Non-Junction Grid Bottlenecks
          </CardTitle>
          <p className="mt-2 text-sm text-muted-foreground">
            These clusters come from valid-coordinate records without named junctions, grouped into 0.001-degree grids.
          </p>
        </CardHeader>
        <CardContent>
          <div className="grid gap-3 md:grid-cols-[minmax(0,1fr)_220px]">
            <select
              value={selectedDatasetId}
              onChange={(event) => setSelectedDatasetId(event.target.value)}
              className="h-10 rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
            >
              <option value="">Latest spatial dataset</option>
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
          <div className="mt-3 text-sm text-muted-foreground">
            Current dataset: {selectedDataset?.original_filename ?? "latest generated spatial dataset"}
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          title="Hidden Bottlenecks"
          value={formatNumber(bottlenecks?.total)}
          description="Non-junction grids meeting volume and persistence thresholds."
          icon={Grid3X3}
          status={(bottlenecks?.total ?? 0) > 0 ? "success" : "neutral"}
        />
        <MetricCard
          title="Critical Grids"
          value={formatNumber(criticalCount)}
          description="Hidden zones with critical baseline risk."
          icon={ShieldAlert}
          status={criticalCount > 0 ? "critical" : "neutral"}
        />
        <MetricCard
          title="Average Persistence"
          value={averageActiveDays.toFixed(1)}
          description="Average active days across listed hidden bottlenecks."
          icon={TimerReset}
          status={averageActiveDays > 0 ? "success" : "neutral"}
        />
        <MetricCard
          title="Novelty Signal"
          value="Non-junction"
          description="Designed to surface road segments missed by junction-only monitoring."
          icon={Radar}
          status="success"
        />
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Ranked Hidden Bottlenecks</CardTitle>
        </CardHeader>
        <CardContent>
          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Rank</TableHead>
                <TableHead>Grid</TableHead>
                <TableHead>Police Station</TableHead>
                <TableHead>Risk</TableHead>
                <TableHead>Records</TableHead>
                <TableHead>Active Days</TableHead>
                <TableHead>Latest PICS-F</TableHead>
                <TableHead>Predicted Peak</TableHead>
                <TableHead>Corridor Hint</TableHead>
                <TableHead>Action</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {loading ? (
                <TableRow>
                  <TableCell colSpan={10} className="h-24 text-center text-muted-foreground">
                    Loading hidden bottlenecks.
                  </TableCell>
                </TableRow>
              ) : (bottlenecks?.items.length ?? 0) === 0 ? (
                <TableRow>
                  <TableCell colSpan={10} className="h-24 text-center text-muted-foreground">
                    No hidden bottlenecks generated yet. Generate spatial intelligence from Hotspots or Data Quality.
                  </TableCell>
                </TableRow>
              ) : (
                bottlenecks?.items.map((bottleneck, index) => {
                  const prediction = predictionsByHotspot[bottleneck.id];
                  return (
                  <TableRow key={bottleneck.id}>
                    <TableCell className="font-mono">{index + 1}</TableCell>
                    <TableCell>
                      <div className="font-medium">{bottleneck.display_name}</div>
                      <div className="text-xs text-muted-foreground">{bottleneck.grid_id}</div>
                    </TableCell>
                    <TableCell>{bottleneck.police_station ?? "-"}</TableCell>
                    <TableCell>
                      <Badge variant={riskVariant(bottleneck.risk_level)}>
                        {bottleneck.risk_level} {bottleneck.baseline_risk_score.toFixed(1)}
                      </Badge>
                    </TableCell>
                    <TableCell className="font-mono">{formatNumber(bottleneck.total_records)}</TableCell>
                    <TableCell className="font-mono">{formatNumber(bottleneck.active_days)}</TableCell>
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
                    <TableCell>{bottleneck.corridor_name ?? "-"}</TableCell>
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
