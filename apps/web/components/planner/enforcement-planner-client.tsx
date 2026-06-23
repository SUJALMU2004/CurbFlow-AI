"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  CalendarClock,
  Download,
  FileText,
  Layers3,
  Loader2,
  MapPinned,
  ShieldCheck,
  Sparkles,
  Target,
  TrendingUp
} from "lucide-react";

import { MetricCard } from "@/components/cards/metric-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, ApiError } from "@/lib/api";
import type {
  DatasetListItem,
  EnforcementPlanDetail,
  EnforcementPlanItem,
  EnforcementPlanItemListResponse,
  EnforcementPlanRunListResponse,
  EnforcementPlanSummary,
  PlannerConfig,
  PredictionRunListResponse,
  PredictionSummary
} from "@/lib/types";

const planningModes = [
  { value: "balanced", label: "Balanced" },
  { value: "risk_first", label: "Risk First" },
  { value: "hidden_bottleneck_first", label: "Hidden Bottleneck First" },
  { value: "high_confidence_first", label: "High Confidence First" }
];

const priorityOrder = ["urgent_priority", "high_priority", "priority_watch", "monitor"];

function formatNumber(value: number | null | undefined, digits = 0): string {
  return (value ?? 0).toLocaleString(undefined, {
    maximumFractionDigits: digits,
    minimumFractionDigits: digits
  });
}

function formatDate(value?: string | null): string {
  return value ? new Date(value).toLocaleDateString() : "Not generated";
}

function formatDateTime(value?: string | null): string {
  return value ? new Date(value).toLocaleString() : "Not available";
}

function formatPlanningMode(value?: string | null): string {
  return value ? value.replaceAll("_", " ") : "Not available";
}

function shortId(value?: string | null): string {
  return value ? value.slice(0, 8) : "Not available";
}

function priorityVariant(level: string): "critical" | "warning" | "success" | "secondary" {
  if (level === "urgent_priority") return "critical";
  if (level === "high_priority") return "warning";
  if (level === "priority_watch") return "success";
  return "secondary";
}

export function EnforcementPlannerClient() {
  const searchParams = useSearchParams();
  const requestedPredictionRunId = searchParams.get("prediction_run_id");
  const [datasets, setDatasets] = useState<DatasetListItem[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [predictionRunId, setPredictionRunId] = useState(requestedPredictionRunId ?? "");
  const [predictionSummary, setPredictionSummary] = useState<PredictionSummary | null>(null);
  const [predictionRuns, setPredictionRuns] = useState<PredictionRunListResponse | null>(null);
  const [planRuns, setPlanRuns] = useState<EnforcementPlanRunListResponse | null>(null);
  const [planDetail, setPlanDetail] = useState<EnforcementPlanDetail | null>(null);
  const [planItems, setPlanItems] = useState<EnforcementPlanItemListResponse | null>(null);
  const [planSummary, setPlanSummary] = useState<EnforcementPlanSummary | null>(null);
  const [selectedItem, setSelectedItem] = useState<EnforcementPlanItem | null>(null);
  const [planningMode, setPlanningMode] = useState<NonNullable<PlannerConfig["planning_mode"]>>("balanced");
  const [maxItems, setMaxItems] = useState(50);
  const [planningUnits, setPlanningUnits] = useState(6);
  const [maxItemsPerUnit, setMaxItemsPerUnit] = useState(8);
  const [includeHidden, setIncludeHidden] = useState(true);
  const [hiddenMinShare, setHiddenMinShare] = useState(0.3);
  const [minConfidence, setMinConfidence] = useState(0);
  const [policeStation, setPoliceStation] = useState("");
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const selectedDataset = datasets.find((dataset) => dataset.id === selectedDatasetId);
  const latestPlan = planDetail?.run ?? planRuns?.items[0] ?? null;
  const effectiveCapacity = Math.min(maxItems, planningUnits * maxItemsPerUnit);

  const loadPlan = useCallback(async (planRunId: string) => {
    const [detailResponse, itemsResponse, summaryResponse] = await Promise.all([
      api.getEnforcementPlan(planRunId),
      api.getEnforcementPlanItems(planRunId, { limit: 100 }),
      api.getEnforcementPlanSummary(planRunId)
    ]);
    setPlanDetail(detailResponse);
    setPlanItems(itemsResponse);
    setPlanSummary(summaryResponse);
    setSelectedItem(itemsResponse.items[0] ?? null);
  }, []);

  const loadDatasetState = useCallback(
    async (datasetId: string) => {
      const [summaryResponse, runsResponse, plansResponse] = await Promise.all([
        api.getPredictionSummary({ datasetId }),
        api.listPredictionRuns({ datasetId, status: "completed", limit: 20 }),
        api.getEnforcementPlans({ datasetId, status: "completed", limit: 20 })
      ]);
      setPredictionSummary(summaryResponse);
      setPredictionRuns(runsResponse);
      setPlanRuns(plansResponse);
      const runId = requestedPredictionRunId ?? summaryResponse.run?.id ?? "";
      setPredictionRunId((current) => current || runId);
      const plan = plansResponse.items[0];
      if (plan) {
        await loadPlan(plan.id);
      } else {
        setPlanDetail(null);
        setPlanItems(null);
        setPlanSummary(null);
        setSelectedItem(null);
      }
    },
    [loadPlan, requestedPredictionRunId]
  );

  useEffect(() => {
    let mounted = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const datasetResponse = await api.listDatasets();
        if (!mounted) return;
        setDatasets(datasetResponse.items);
        const datasetId = datasetResponse.items[0]?.id ?? "";
        setSelectedDatasetId(datasetId);
        if (datasetId) {
          await loadDatasetState(datasetId);
        }
      } catch (caught) {
        if (mounted) {
          setError(caught instanceof ApiError ? caught.message : "Unable to load enforcement planner.");
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }
    load();
    return () => {
      mounted = false;
    };
  }, [loadDatasetState]);

  async function handleDatasetChange(datasetId: string) {
    setSelectedDatasetId(datasetId);
    setPredictionRunId("");
    setLoading(true);
    try {
      await loadDatasetState(datasetId);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Unable to load dataset planner state.");
    } finally {
      setLoading(false);
    }
  }

  async function handleGenerate() {
    if (!selectedDatasetId) {
      setError("Select a processed dataset before generating an enforcement plan.");
      return;
    }
    setGenerating(true);
    setError(null);
    setMessage(null);
    try {
      const result = await api.generateEnforcementPlan(selectedDatasetId, {
        prediction_run_id: predictionRunId || predictionSummary?.run?.id || undefined,
        planning_mode: planningMode,
        risk_levels: ["high", "critical"],
        max_items: maxItems,
        planning_units: planningUnits,
        max_items_per_unit: maxItemsPerUnit,
        include_hidden_bottlenecks: includeHidden,
        hidden_min_share: hiddenMinShare,
        min_confidence_score: minConfidence,
        police_station: policeStation.trim() || null,
        time_windows: [],
        allow_moderate_fallback: false,
        force: true
      });
      setMessage(`${result.message}. Selected ${result.total_selected_items} zones from capacity ${result.effective_max_items}.`);
      await loadDatasetState(selectedDatasetId);
      await loadPlan(result.plan_run_id);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Unable to generate enforcement plan.");
    } finally {
      setGenerating(false);
    }
  }

  const stationSummary = useMemo(() => {
    const entries = Object.entries(planSummary?.station_summary ?? {});
    return entries.sort((a, b) => b[1] - a[1]).slice(0, 6);
  }, [planSummary]);

  const timeSummary = useMemo(() => {
    const entries = Object.entries(planSummary?.time_window_summary ?? {});
    return entries.sort((a, b) => b[1] - a[1]);
  }, [planSummary]);

  return (
    <div className="space-y-6">
      {error ? (
        <Alert className="border-amber-200 bg-amber-50">
          <AlertTitle>Planner status</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      {message ? (
        <Alert className="border-emerald-200 bg-emerald-50">
          <ShieldCheck className="h-4 w-4" />
          <AlertTitle>Plan generated</AlertTitle>
          <AlertDescription>{message}</AlertDescription>
        </Alert>
      ) : null}

      <Card>
        <CardHeader>
          <CardTitle>Next Operational Day Enforcement Priority Plan</CardTitle>
          <CardDescription>
            Planning units are decision-support groupings, not dispatch orders or exact routes.
          </CardDescription>
        </CardHeader>
        <CardContent className="grid gap-4 lg:grid-cols-[1.25fr_1fr]">
          <div className="grid gap-3 sm:grid-cols-2">
            <Label className="text-sm">
              Dataset
              <select
                value={selectedDatasetId}
                onChange={(event) => handleDatasetChange(event.target.value)}
                className="mt-1 h-10 w-full rounded-md border bg-background px-3 text-sm"
              >
                {datasets.map((dataset) => (
                  <option key={dataset.id} value={dataset.id}>
                    {dataset.original_filename}
                  </option>
                ))}
              </select>
            </Label>
            <Label className="text-sm">
              Prediction Run
              <select
                value={predictionRunId}
                onChange={(event) => setPredictionRunId(event.target.value)}
                className="mt-1 h-10 w-full rounded-md border bg-background px-3 text-sm"
              >
                <option value="">Latest completed prediction run</option>
                {predictionRuns?.items.map((run) => (
                  <option key={run.id} value={run.id}>
                    {run.prediction_date} - {run.status}
                  </option>
                ))}
              </select>
            </Label>
            <Label className="text-sm">
              Planning mode
              <select
                value={planningMode}
                onChange={(event) => setPlanningMode(event.target.value as NonNullable<PlannerConfig["planning_mode"]>)}
                className="mt-1 h-10 w-full rounded-md border bg-background px-3 text-sm"
              >
                {planningModes.map((mode) => (
                  <option key={mode.value} value={mode.value}>
                    {mode.label}
                  </option>
                ))}
              </select>
            </Label>
            <Label className="text-sm">
              Police station filter
              <Input value={policeStation} onChange={(event) => setPoliceStation(event.target.value)} placeholder="Optional" className="mt-1" />
            </Label>
            <Label className="text-sm">
              Max items
              <Input type="number" min={1} max={500} value={maxItems} onChange={(event) => setMaxItems(Number(event.target.value))} className="mt-1" />
            </Label>
            <Label className="text-sm">
              Planning units
              <Input type="number" min={1} max={50} value={planningUnits} onChange={(event) => setPlanningUnits(Number(event.target.value))} className="mt-1" />
            </Label>
            <Label className="text-sm">
              Items per unit
              <Input type="number" min={1} max={50} value={maxItemsPerUnit} onChange={(event) => setMaxItemsPerUnit(Number(event.target.value))} className="mt-1" />
            </Label>
            <Label className="text-sm">
              Minimum confidence
              <Input type="number" min={0} max={100} value={minConfidence} onChange={(event) => setMinConfidence(Number(event.target.value))} className="mt-1" />
            </Label>
            <Label className="flex items-center gap-2 text-sm">
              <input type="checkbox" checked={includeHidden} onChange={(event) => setIncludeHidden(event.target.checked)} />
              Include hidden bottlenecks
            </Label>
            <Label className="text-sm">
              Hidden minimum share
              <Input type="number" min={0} max={1} step={0.05} value={hiddenMinShare} onChange={(event) => setHiddenMinShare(Number(event.target.value))} className="mt-1" />
            </Label>
          </div>
          <div className="rounded-lg border bg-slate-50 p-4">
            <p className="text-sm font-semibold">Readiness</p>
            <dl className="mt-3 space-y-2 text-sm">
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground">Dataset</dt>
                <dd className="truncate font-medium">{selectedDataset?.original_filename ?? "Not selected"}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground">Prediction Intelligence</dt>
                <dd>{predictionSummary?.run ? "Generated" : "Not Generated"}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground">Forecast date</dt>
                <dd>{formatDate(predictionSummary?.run?.prediction_date)}</dd>
              </div>
              <div className="flex justify-between gap-3">
                <dt className="text-muted-foreground">Effective capacity</dt>
                <dd>{effectiveCapacity}</dd>
              </div>
            </dl>
            <Button onClick={handleGenerate} disabled={loading || generating || !selectedDatasetId || !predictionSummary?.run} className="mt-4 w-full">
              {generating ? <Loader2 className="mr-2 h-4 w-4 animate-spin" /> : <Sparkles className="mr-2 h-4 w-4" />}
              {latestPlan ? "Regenerate Enforcement Plan" : "Generate Enforcement Plan"}
            </Button>
            {!predictionSummary?.run && !loading ? (
              <p className="mt-3 text-sm text-muted-foreground">
                Prediction Intelligence must be generated before creating an Enforcement Plan.
              </p>
            ) : null}
          </div>
        </CardContent>
      </Card>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard title="Plan Date" value={formatDate(latestPlan?.plan_date)} description="Uses the prediction run date." icon={CalendarClock} status={latestPlan ? "success" : "neutral"} />
        <MetricCard title="Recommended Zones" value={formatNumber(latestPlan?.total_selected_items)} description={`${formatNumber(latestPlan?.hidden_grid_items)} hidden, ${formatNumber(latestPlan?.junction_items)} junction.`} icon={Target} status={(latestPlan?.total_selected_items ?? 0) > 0 ? "success" : "neutral"} />
        <MetricCard title="Planning Units" value={formatNumber(latestPlan?.planning_units_created)} description={`Capacity ${formatNumber(latestPlan?.effective_max_items)} zones.`} icon={Layers3} status={(latestPlan?.planning_units_created ?? 0) > 0 ? "success" : "neutral"} />
        <MetricCard title="Average EPS" value={formatNumber(latestPlan?.average_eps, 1)} description={`Average confidence ${formatNumber(latestPlan?.average_confidence, 1)}%.`} icon={TrendingUp} status={(latestPlan?.average_eps ?? 0) >= 66 ? "warning" : "neutral"} />
      </div>

      {latestPlan ? (
        <Card>
          <CardHeader>
            <CardTitle>Latest Completed Enforcement Plan</CardTitle>
            <CardDescription>Current plan shown by default in planner summaries and the optional map enforcement layer.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 text-sm sm:grid-cols-2 xl:grid-cols-5">
            <div>
              <p className="text-muted-foreground">Planning Mode</p>
              <p className="font-medium capitalize">{formatPlanningMode(latestPlan.planning_mode)}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Selected Items</p>
              <p className="font-mono font-medium">{formatNumber(latestPlan.total_selected_items)}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Plan Date</p>
              <p className="font-medium">{formatDate(latestPlan.plan_date)}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Plan ID</p>
              <p className="font-mono font-medium">{shortId(latestPlan.id)}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Created</p>
              <p className="font-medium">{formatDateTime(latestPlan.created_at)}</p>
            </div>
            <div className="flex flex-wrap gap-2 sm:col-span-2 xl:col-span-5">
              <Button variant="outline" asChild>
                <Link href={`/reports?plan_run_id=${latestPlan.id}`}>
                  <FileText />
                  Open Evaluation Report
                </Link>
              </Button>
              <Button variant="outline" asChild>
                <a href={api.getPlanCsvUrl({ planRunId: latestPlan.id })}>
                  <Download />
                  Download Plan CSV
                </a>
              </Button>
            </div>
          </CardContent>
        </Card>
      ) : null}

      <div className="grid gap-6 xl:grid-cols-[1.05fr_0.95fr]">
        <Card>
          <CardHeader>
            <CardTitle>Planning Units</CardTitle>
            <CardDescription>Suggested station/time-window groupings for recommended enforcement attention.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 md:grid-cols-2">
            {planDetail?.units.length ? (
              planDetail.units.map((unit) => (
                <div key={unit.id} className="rounded-lg border p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-medium">{unit.unit_label}</p>
                      <p className="text-sm text-muted-foreground">{unit.item_count} zones, EPS {formatNumber(unit.average_eps, 1)}</p>
                    </div>
                    <Badge variant="secondary">{unit.recommended_time_window_label}</Badge>
                  </div>
                  <p className="mt-2 text-sm text-muted-foreground">Predicted records covered {formatNumber(unit.predicted_records_covered, 1)}</p>
                  <ul className="mt-2 space-y-1 text-sm">
                    {(unit.top_zone_names ?? []).map((zone, index) => (
                      <li key={`${unit.id}-${zone}-${index}`} className="truncate">- {zone}</li>
                    ))}
                  </ul>
                </div>
              ))
            ) : (
              <div className="rounded-lg border border-dashed p-6 text-sm text-muted-foreground md:col-span-2">
                No enforcement plan generated yet.
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Coverage Summary</CardTitle>
            <CardDescription>Priority, station, and time-window distribution.</CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            <div>
              <p className="text-sm font-medium">Priority Levels</p>
              <div className="mt-2 space-y-2">
                {priorityOrder.map((level) => {
                  const count = planSummary?.priority_summary[level] ?? 0;
                  const max = Math.max(...priorityOrder.map((item) => planSummary?.priority_summary[item] ?? 0), 1);
                  return (
                    <div key={level}>
                      <div className="flex justify-between text-xs text-muted-foreground">
                        <span>{level.replaceAll("_", " ")}</span>
                        <span>{count}</span>
                      </div>
                      <div className="mt-1 h-2 rounded-full bg-slate-100">
                        <div className="h-2 rounded-full bg-primary" style={{ width: `${(count / max) * 100}%` }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
            <div>
              <p className="text-sm font-medium">Top Police Stations</p>
              <div className="mt-2 space-y-1 text-sm">
                {stationSummary.length ? stationSummary.map(([station, count]) => (
                  <div key={station} className="flex justify-between gap-3">
                    <span className="truncate">{station}</span>
                    <span className="font-mono">{count}</span>
                  </div>
                )) : <p className="text-muted-foreground">No station summary available.</p>}
              </div>
            </div>
            <div>
              <p className="text-sm font-medium">Time Windows</p>
              <div className="mt-2 flex flex-wrap gap-2">
                {timeSummary.length ? timeSummary.map(([window, count]) => (
                  <Badge key={window} variant="outline">{window.replaceAll("_", " ")}: {count}</Badge>
                )) : <Badge variant="outline">No plan</Badge>}
              </div>
            </div>
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-[1.5fr_0.8fr]">
        <Card>
          <CardHeader className="flex-row items-center justify-between gap-4">
            <div>
              <CardTitle>Priority Action Table</CardTitle>
              <CardDescription>Ranked recommendations by EPS, PICS-F, predicted pressure, and confidence.</CardDescription>
            </div>
            <Button asChild variant="outline" size="sm">
              <Link href="/map">
                <MapPinned className="mr-2 h-4 w-4" />
                Open Map
              </Link>
            </Button>
          </CardHeader>
          <CardContent>
            <div className="overflow-x-auto">
              <Table>
                <TableHeader>
                  <TableRow>
                    <TableHead>Rank</TableHead>
                    <TableHead>Zone</TableHead>
                    <TableHead>Priority</TableHead>
                    <TableHead>Unit</TableHead>
                    <TableHead>EPS</TableHead>
                    <TableHead>PICS-F</TableHead>
                    <TableHead>Count</TableHead>
                    <TableHead>Action</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {planItems?.items.length ? (
                    planItems.items.map((item) => (
                      <TableRow key={item.id} className="cursor-pointer" onClick={() => setSelectedItem(item)}>
                        <TableCell className="font-mono">{item.sequence_order}</TableCell>
                        <TableCell>
                          <div className="font-medium">{item.display_name}</div>
                          <div className="text-xs text-muted-foreground">{item.police_station} - {item.recommended_time_window_label}</div>
                        </TableCell>
                        <TableCell>
                          <Badge variant={priorityVariant(item.priority_level)}>{item.priority_label}</Badge>
                        </TableCell>
                        <TableCell>{planDetail?.units.find((unit) => unit.id === item.plan_unit_id)?.unit_label ?? "-"}</TableCell>
                        <TableCell className="font-mono">{formatNumber(item.eps_score, 1)}</TableCell>
                        <TableCell className="font-mono">{formatNumber(item.pics_f_score, 1)}</TableCell>
                        <TableCell className="font-mono">{formatNumber(item.predicted_record_count, 1)}</TableCell>
                        <TableCell>{item.action_label}</TableCell>
                      </TableRow>
                    ))
                  ) : (
                    <TableRow>
                      <TableCell colSpan={8} className="py-8 text-center text-sm text-muted-foreground">
                        {loading ? "Loading planner..." : "No enforcement plan items available."}
                      </TableCell>
                    </TableRow>
                  )}
                </TableBody>
              </Table>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Selected Recommendation</CardTitle>
            <CardDescription>Reasoning, action, and linked prediction context.</CardDescription>
          </CardHeader>
          <CardContent>
            {selectedItem ? (
              <div className="space-y-4">
                <div>
                  <Badge variant={priorityVariant(selectedItem.priority_level)}>{selectedItem.priority_label}</Badge>
                  <h3 className="mt-2 text-base font-semibold">{selectedItem.display_name}</h3>
                  <p className="text-sm text-muted-foreground">{selectedItem.hotspot_type} - {selectedItem.police_station}</p>
                </div>
                <dl className="grid grid-cols-2 gap-3 text-sm">
                  <div><dt className="text-muted-foreground">EPS</dt><dd className="font-mono font-semibold">{formatNumber(selectedItem.eps_score, 1)}</dd></div>
                  <div><dt className="text-muted-foreground">PICS-F</dt><dd className="font-mono font-semibold">{formatNumber(selectedItem.pics_f_score, 1)}</dd></div>
                  <div><dt className="text-muted-foreground">Confidence</dt><dd className="font-mono font-semibold">{formatNumber(selectedItem.confidence_score, 1)}%</dd></div>
                  <div><dt className="text-muted-foreground">Predicted count</dt><dd className="font-mono font-semibold">{formatNumber(selectedItem.predicted_record_count, 1)}</dd></div>
                  <div className="col-span-2"><dt className="text-muted-foreground">Time window</dt><dd>{selectedItem.recommended_time_window_label}</dd></div>
                  <div className="col-span-2"><dt className="text-muted-foreground">Action</dt><dd>{selectedItem.action_label}</dd></div>
                </dl>
                <p className="rounded-lg border bg-slate-50 p-3 text-sm leading-6 text-muted-foreground">{selectedItem.reason_text}</p>
                <p className="rounded-lg border bg-white p-3 text-sm leading-6">{selectedItem.recommendation_text}</p>
                <Button asChild variant="outline" size="sm" className="w-full">
                  <Link href={`/predictions`}>Open Prediction Intelligence</Link>
                </Button>
              </div>
            ) : (
              <div className="rounded-lg border border-dashed p-6 text-sm text-muted-foreground">Select a plan item to inspect details.</div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
