"use client";

import { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  BarChart3,
  CalendarClock,
  FileText,
  Gauge,
  Loader2,
  MapPinned,
  RefreshCw,
  Route,
  ShieldAlert,
  Sparkles,
  Target,
  TrendingUp
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

import { MetricCard } from "@/components/cards/metric-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, ApiError } from "@/lib/api";
import type {
  DatasetListItem,
  GeneratePredictionsResponse,
  PredictionDetail,
  PredictionListItem,
  PredictionListResponse,
  PredictionRunListResponse,
  PredictionSummary
} from "@/lib/types";

const CHART_COLORS = ["#dc2626", "#f97316", "#facc15", "#22c55e", "#2563eb", "#8b5cf6"];

function formatNumber(value: number | null | undefined, digits = 0): string {
  return (value ?? 0).toLocaleString(undefined, {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits
  });
}

function formatDate(value: string | null | undefined): string {
  return value ? new Date(`${value}T00:00:00`).toLocaleDateString() : "Not generated";
}

function titleize(value: string | null | undefined): string {
  return (value ?? "unknown").replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function riskVariant(riskLevel: string | null | undefined) {
  if (riskLevel === "critical") {
    return "critical" as const;
  }
  if (riskLevel === "high") {
    return "warning" as const;
  }
  if (riskLevel === "moderate") {
    return "secondary" as const;
  }
  return "outline" as const;
}

function chooseDefaultDataset(datasets: DatasetListItem[], currentId: string): string {
  if (currentId && datasets.some((dataset) => dataset.id === currentId)) {
    return currentId;
  }
  return (
    datasets.find((dataset) => dataset.status === "spatial_ready")?.id ??
    datasets.find((dataset) => dataset.status === "processed")?.id ??
    datasets[0]?.id ??
    ""
  );
}

function confidenceDistribution(items: PredictionListItem[]) {
  const counts = items.reduce<Record<string, number>>((accumulator, item) => {
    accumulator[item.confidence_label] = (accumulator[item.confidence_label] ?? 0) + 1;
    return accumulator;
  }, {});
  return Object.entries(counts).map(([name, value]) => ({ name: titleize(name), value }));
}

function peakWindowDistribution(items: PredictionListItem[]) {
  const counts = items.reduce<Record<string, number>>((accumulator, item) => {
    const key = item.top_peak_window_label ?? "Unknown";
    accumulator[key] = (accumulator[key] ?? 0) + 1;
    return accumulator;
  }, {});
  return Object.entries(counts).map(([name, count]) => ({ name, count }));
}

export function PredictionIntelligenceClient() {
  const [datasets, setDatasets] = useState<DatasetListItem[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [summary, setSummary] = useState<PredictionSummary | null>(null);
  const [runs, setRuns] = useState<PredictionRunListResponse | null>(null);
  const [predictions, setPredictions] = useState<PredictionListResponse | null>(null);
  const [selectedPrediction, setSelectedPrediction] = useState<PredictionDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [generationResult, setGenerationResult] = useState<GeneratePredictionsResponse | null>(null);

  const loadDatasets = useCallback(async () => {
    const response = await api.listDatasets();
    setDatasets(response.items);
    setSelectedDatasetId((current) => chooseDefaultDataset(response.items, current));
    return response.items;
  }, []);

  const loadPredictionData = useCallback(async (datasetId: string) => {
    const params = datasetId ? { datasetId } : {};
    const [summaryResponse, predictionResponse, runResponse] = await Promise.all([
      api.getPredictionSummary(params),
      api.getPredictions({ ...params, limit: 50 }),
      api.listPredictionRuns({ datasetId: datasetId || undefined, limit: 20 })
    ]);
    setSummary(summaryResponse);
    setPredictions(predictionResponse);
    setRuns(runResponse);
    if (summaryResponse.top_prediction) {
      const detail = await api.getPredictionDetail(summaryResponse.top_prediction.id);
      setSelectedPrediction(detail);
    } else {
      setSelectedPrediction(null);
    }
  }, []);

  useEffect(() => {
    let mounted = true;
    async function load() {
      setLoading(true);
      try {
        const items = await loadDatasets();
        const datasetId = chooseDefaultDataset(items, "");
        if (mounted) {
          await loadPredictionData(datasetId);
          setMessage(null);
        }
      } catch (caught) {
        if (mounted) {
          setMessage(caught instanceof ApiError ? caught.message : "Unable to load prediction intelligence.");
        }
      } finally {
        if (mounted) {
          setLoading(false);
        }
      }
    }
    load();
    return () => {
      mounted = false;
    };
  }, [loadDatasets, loadPredictionData]);

  async function handleDatasetChange(datasetId: string) {
    setSelectedDatasetId(datasetId);
    setLoading(true);
    try {
      await loadPredictionData(datasetId);
      setMessage(null);
    } catch (caught) {
      setMessage(caught instanceof ApiError ? caught.message : "Unable to load predictions for this dataset.");
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerate() {
    if (!selectedDatasetId) {
      setMessage("Select a processed dataset before generating prediction intelligence.");
      return;
    }
    setGenerating(true);
    setMessage("Generating Next Operational Day Forecast. This can take a few minutes on the real dataset.");
    try {
      const response = await api.generatePredictions(selectedDatasetId, {
        force: true,
        run_backtest: true,
        horizon_days: 1
      });
      setGenerationResult(response);
      await loadPredictionData(selectedDatasetId);
      setMessage(response.message);
    } catch (caught) {
      setMessage(caught instanceof ApiError ? caught.message : "Prediction generation failed.");
    } finally {
      setGenerating(false);
    }
  }

  async function selectPrediction(item: PredictionListItem) {
    try {
      const detail = await api.getPredictionDetail(item.id);
      setSelectedPrediction(detail);
    } catch (caught) {
      setMessage(caught instanceof ApiError ? caught.message : "Unable to load prediction detail.");
    }
  }

  const tableItems = predictions?.items ?? [];
  const run = summary?.run ?? null;
  const backtest = summary?.backtest ?? null;
  const noDatasets = !loading && datasets.length === 0;
  const noRun = !loading && datasets.length > 0 && !run;
  const tableEmpty = !loading && Boolean(run) && tableItems.length === 0;

  return (
    <div className="flex flex-col gap-6">
      {message ? (
        <Alert className="border-amber-200 bg-amber-50">
          <AlertTriangle className="h-4 w-4" />
          <AlertTitle>Prediction status</AlertTitle>
          <AlertDescription>{message}</AlertDescription>
        </Alert>
      ) : null}

      <Card>
        <CardHeader className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <CardTitle className="flex items-center gap-2">
              <Sparkles className="h-5 w-5 text-primary" />
              Next Operational Day Forecast
            </CardTitle>
            <CardDescription className="mt-2 max-w-3xl">
              Forecast date is based on the latest date available in the uploaded dataset. CurbFlow predicts future parking-induced congestion risk across known junctions and hidden bottlenecks.
            </CardDescription>
          </div>
          <Button onClick={handleGenerate} disabled={!selectedDatasetId || generating}>
            {generating ? <Loader2 className="animate-spin" /> : <RefreshCw />}
            {run ? "Regenerate Forecast" : "Generate Next Operational Day Forecast"}
          </Button>
        </CardHeader>
        <CardContent className="grid gap-3 lg:grid-cols-[minmax(0,1fr)_220px_240px]">
          <select
            value={selectedDatasetId}
            onChange={(event) => handleDatasetChange(event.target.value)}
            className="h-10 rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
          >
            <option value="">Select dataset</option>
            {datasets.map((dataset) => (
              <option key={dataset.id} value={dataset.id}>
                {dataset.original_filename} - {dataset.status}
              </option>
            ))}
          </select>
          <Button variant="outline" asChild>
            <Link href="/map">
              <MapPinned />
              Open Map
            </Link>
          </Button>
          <Button variant="outline" asChild disabled={!run}>
            <Link href={run ? `/planner?prediction_run_id=${run.id}` : "/planner"}>
              <Route />
              Create Enforcement Plan
            </Link>
          </Button>
          <Button variant="outline" asChild disabled={!run}>
            <Link href={run ? `/reports?prediction_run_id=${run.id}` : "/reports"}>
              <FileText />
              Open Evaluation Report
            </Link>
          </Button>
        </CardContent>
      </Card>

      {noDatasets ? (
        <Alert>
          <AlertTitle>No processed dataset</AlertTitle>
          <AlertDescription>Upload and process a CSV from Data Quality before generating predictions.</AlertDescription>
        </Alert>
      ) : null}

      {noRun ? (
        <Alert>
          <AlertTitle>No prediction run generated yet</AlertTitle>
          <AlertDescription>
            Generate the Next Operational Day Forecast after Phase 2 processing and Phase 3 spatial intelligence are complete.
          </AlertDescription>
        </Alert>
      ) : null}

      {runs?.items.some((item) => item.status === "failed") ? (
        <Alert className="border-red-200 bg-red-50">
          <AlertTitle>Latest failed generation detected</AlertTitle>
          <AlertDescription>
            {runs.items.find((item) => item.status === "failed")?.error_message ?? "A previous prediction generation failed."}
          </AlertDescription>
        </Alert>
      ) : null}

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard title="Forecast Date" value={formatDate(run?.prediction_date ?? generationResult?.prediction_date)} description="Next operational day from dataset history." icon={CalendarClock} status={run ? "success" : "neutral"} />
        <MetricCard title="Predicted High-Risk Zones" value={formatNumber(run?.high_risk_count ?? 0)} description="PICS-F level high." icon={ShieldAlert} status={(run?.high_risk_count ?? 0) > 0 ? "warning" : "neutral"} />
        <MetricCard title="Predicted Critical Zones" value={formatNumber(run?.critical_risk_count ?? 0)} description="Critical predictions are not forced." icon={Target} status={(run?.critical_risk_count ?? 0) > 0 ? "critical" : "neutral"} />
        <MetricCard title="Average Confidence" value={`${formatNumber(run?.avg_confidence_score ?? 0, 1)}%`} description="Data sufficiency and stability score." icon={Gauge} status={(run?.avg_confidence_score ?? 0) >= 60 ? "success" : "neutral"} />
        <MetricCard title="Top Predicted Zone" value={summary?.top_prediction?.display_name ?? "Not generated"} description={`PICS-F ${formatNumber(summary?.top_prediction?.pics_f_score, 1)}`} icon={TrendingUp} status={summary?.top_prediction ? "success" : "neutral"} />
        <MetricCard title="Top Hidden Bottleneck" value={summary?.top_hidden_bottleneck?.display_name ?? "Not generated"} description={`PICS-F ${formatNumber(summary?.top_hidden_bottleneck?.pics_f_score, 1)}`} icon={MapPinned} status={summary?.top_hidden_bottleneck ? "warning" : "neutral"} />
        <MetricCard title="Backtest Precision@25" value={backtest?.precision_at_25 === null || backtest?.precision_at_25 === undefined ? "Unavailable" : `${formatNumber(backtest.precision_at_25 * 100, 1)}%`} description="Top-25 overlap in validation." icon={BarChart3} status={backtest ? "success" : "neutral"} />
        <MetricCard title="Prediction Rows" value={formatNumber(run?.predictions_count ?? 0)} description={`${formatNumber(run?.feature_rows_count ?? 0)} daily feature rows.`} icon={Sparkles} status={(run?.predictions_count ?? 0) > 0 ? "success" : "neutral"} />
      </div>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.5fr)_minmax(320px,0.75fr)]">
        <Card>
          <CardHeader>
            <CardTitle>Top Predictions</CardTitle>
            <CardDescription>
              Ranked by PICS-F, predicted record pressure, and confidence. Regenerating will replace predictions for this dataset and forecast date.
            </CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="flex min-h-48 items-center justify-center text-sm text-muted-foreground">
                <Loader2 className="mr-2 h-4 w-4 animate-spin" />
                Loading predictions
              </div>
            ) : tableEmpty ? (
              <div className="rounded-lg border border-dashed p-6 text-sm text-muted-foreground">Prediction table is empty for this run.</div>
            ) : (
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Rank</TableHead>
                    <TableHead>Zone Name</TableHead>
                    <TableHead>Type</TableHead>
                    <TableHead>PICS-F</TableHead>
                    <TableHead>Level</TableHead>
                    <TableHead>Count</TableHead>
                    <TableHead>Peak Window</TableHead>
                    <TableHead>Confidence</TableHead>
                    <TableHead>Action</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {tableItems.map((item) => (
                    <TableRow key={item.id}>
                      <TableCell className="font-mono">{item.rank_overall ?? "-"}</TableCell>
                      <TableCell>
                        <div className="font-medium">{item.display_name}</div>
                        <div className="text-xs text-muted-foreground">{item.police_station ?? "Unknown station"}</div>
                      </TableCell>
                      <TableCell>{titleize(item.hotspot_type)}</TableCell>
                      <TableCell className="font-mono font-semibold">{formatNumber(item.pics_f_score, 1)}</TableCell>
                      <TableCell>
                        <Badge variant={riskVariant(item.predicted_risk_level)}>{titleize(item.predicted_risk_level)}</Badge>
                      </TableCell>
                      <TableCell className="font-mono">{formatNumber(item.predicted_record_count, 1)}</TableCell>
                      <TableCell>{item.top_peak_window_label ?? "Unavailable"}</TableCell>
                      <TableCell>{formatNumber(item.confidence_score, 1)}%</TableCell>
                      <TableCell>
                        <Button variant="ghost" size="sm" onClick={() => selectPrediction(item)}>
                          Details
                        </Button>
                      </TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Prediction Detail</CardTitle>
            <CardDescription>PICS-F explanation, confidence, peak windows, and recommendation.</CardDescription>
          </CardHeader>
          <CardContent>
            {selectedPrediction ? (
              <div className="space-y-4">
                <div>
                  <Badge variant={riskVariant(selectedPrediction.predicted_risk_level)}>
                    {titleize(selectedPrediction.predicted_risk_level)}
                  </Badge>
                  <h3 className="mt-2 text-lg font-semibold">{selectedPrediction.display_name}</h3>
                  <p className="text-sm text-muted-foreground">{selectedPrediction.police_station ?? "Unknown police station"}</p>
                </div>
                <dl className="grid grid-cols-2 gap-3 text-sm">
                  <div>
                    <dt className="text-muted-foreground">PICS-F</dt>
                    <dd className="font-mono font-semibold">{formatNumber(selectedPrediction.pics_f_score, 1)}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Predicted Count</dt>
                    <dd className="font-mono font-semibold">{formatNumber(selectedPrediction.predicted_record_count, 1)}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Confidence</dt>
                    <dd className="font-mono font-semibold">{formatNumber(selectedPrediction.confidence_score, 1)}%</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Peak Window</dt>
                    <dd className="font-medium">{selectedPrediction.top_peak_window_label ?? "Unavailable"}</dd>
                  </div>
                </dl>
                <div className="rounded-lg border bg-slate-50 p-3 text-sm leading-6">
                  {selectedPrediction.explanation_text ?? "Explanation unavailable."}
                </div>
                <div className="rounded-lg border bg-white p-3 text-sm leading-6">
                  <p className="font-medium">Recommendation</p>
                  <p className="mt-1 text-muted-foreground">{selectedPrediction.recommendation_text ?? "Recommendation unavailable."}</p>
                </div>
                <div>
                  <p className="text-sm font-medium">Peak Windows</p>
                  <div className="mt-2 space-y-2">
                    {(selectedPrediction.predicted_peak_windows ?? []).map((window) => (
                      <div key={window.window} className="flex items-center justify-between rounded-md border px-3 py-2 text-sm">
                        <span>{window.label}</span>
                        <span className="font-mono">{formatNumber(window.probability * 100, 1)}%</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="rounded-lg border border-dashed p-6 text-sm text-muted-foreground">Select a prediction to inspect details.</div>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-3">
        <Card>
          <CardHeader>
            <CardTitle>Peak Window Distribution</CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            {tableItems.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={peakWindowDistribution(tableItems)}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-muted-foreground">No peak-window data yet.</div>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Confidence Distribution</CardTitle>
          </CardHeader>
          <CardContent className="h-72">
            {tableItems.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={confidenceDistribution(tableItems)} dataKey="value" nameKey="name" outerRadius={90} label>
                    {confidenceDistribution(tableItems).map((entry, index) => (
                      <Cell key={entry.name} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-muted-foreground">No confidence data yet.</div>
            )}
          </CardContent>
        </Card>
        <Card>
          <CardHeader>
            <CardTitle>Backtest Metrics</CardTitle>
            <CardDescription>Walk-forward validation over the latest available historical dates.</CardDescription>
          </CardHeader>
          <CardContent>
            {backtest ? (
              <dl className="grid grid-cols-2 gap-3 text-sm">
                <div>
                  <dt className="text-muted-foreground">MAE</dt>
                  <dd className="font-mono font-semibold">{formatNumber(backtest.mae, 2)}</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">RMSE</dt>
                  <dd className="font-mono font-semibold">{formatNumber(backtest.rmse, 2)}</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Precision@10</dt>
                  <dd className="font-mono font-semibold">{formatNumber((backtest.precision_at_10 ?? 0) * 100, 1)}%</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Precision@25</dt>
                  <dd className="font-mono font-semibold">{formatNumber((backtest.precision_at_25 ?? 0) * 100, 1)}%</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Precision@50</dt>
                  <dd className="font-mono font-semibold">{formatNumber((backtest.precision_at_50 ?? 0) * 100, 1)}%</dd>
                </div>
                <div>
                  <dt className="text-muted-foreground">Validation Days</dt>
                  <dd className="font-mono font-semibold">{backtest.validation_days}</dd>
                </div>
              </dl>
            ) : (
              <div className="rounded-lg border border-dashed p-6 text-sm text-muted-foreground">Backtest metrics unavailable.</div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
