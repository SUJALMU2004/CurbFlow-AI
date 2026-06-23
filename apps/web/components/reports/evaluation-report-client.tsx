"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import {
  AlertTriangle,
  Download,
  FileJson,
  FileText,
  MapPinned,
  Printer,
  Route,
  ShieldCheck,
  Sparkles
} from "lucide-react";

import { MetricCard } from "@/components/cards/metric-card";
import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, ApiError } from "@/lib/api";
import type { EvaluationReport, ReportContext, ReportPlanRunOption, ReportPriorityItem, ReportQueryParams } from "@/lib/types";

function formatNumber(value: number | null | undefined, digits = 0): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "Not available";
  return value.toLocaleString(undefined, { maximumFractionDigits: digits, minimumFractionDigits: digits });
}

function formatPercent(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) return "Not available";
  return `${(value * 100).toFixed(2)}%`;
}

function formatDate(value?: string | null): string {
  return value ? value.slice(0, 10) : "Not available";
}

function titleize(value?: string | null): string {
  return value ? value.replaceAll("_", " ") : "Not available";
}

function badgeForReady(value: boolean): "success" | "warning" {
  return value ? "success" : "warning";
}

function planLabel(plan: ReportPlanRunOption): string {
  return `${plan.short_id} - ${titleize(plan.planning_mode)} - ${plan.total_selected_items} zones - ${formatDate(plan.plan_date)} - ${plan.top_police_station ?? "No station"}`;
}

function priorityVariant(level: string): "critical" | "warning" | "success" | "secondary" {
  if (level === "urgent_priority") return "critical";
  if (level === "high_priority") return "warning";
  if (level === "priority_watch") return "success";
  return "secondary";
}

export function EvaluationReportClient() {
  const searchParams = useSearchParams();
  const [context, setContext] = useState<ReportContext | null>(null);
  const [report, setReport] = useState<EvaluationReport | null>(null);
  const [selectedPlanId, setSelectedPlanId] = useState(searchParams.get("plan_run_id") ?? "");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const initialParams = useMemo<ReportQueryParams>(
    () => ({
      datasetId: searchParams.get("dataset_id") ?? undefined,
      predictionRunId: searchParams.get("prediction_run_id") ?? undefined,
      planRunId: searchParams.get("plan_run_id") ?? undefined
    }),
    [searchParams]
  );

  const loadReport = useCallback(async (params: ReportQueryParams = {}) => {
    setLoading(true);
    setError(null);
    try {
      const [contextResponse, reportResponse] = await Promise.all([
        api.getReportContext(params),
        api.getEvaluationReport(params)
      ]);
      setContext(contextResponse);
      setReport(reportResponse);
      setSelectedPlanId(reportResponse.report_metadata.plan_run_id ?? "");
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Unable to load evaluation report.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReport(initialParams);
  }, [initialParams, loadReport]);

  async function handlePlanChange(planRunId: string) {
    setSelectedPlanId(planRunId);
    await loadReport(planRunId ? { planRunId } : {});
  }

  const metadata = report?.report_metadata;
  const readiness = report?.readiness;
  const selectedPlan = context?.available_plan_runs.find((plan) => plan.id === selectedPlanId) ?? null;
  const jsonUrl = api.getEvaluationJsonUrl(selectedPlanId ? { planRunId: selectedPlanId } : initialParams);
  const csvUrl = selectedPlanId ? api.getPlanCsvUrl({ planRunId: selectedPlanId }) : "";
  const mapUrl = selectedPlanId ? `/map?layer=enforcement&plan_run_id=${selectedPlanId}` : "/map";

  if (loading && !report) {
    return <div className="rounded-lg border bg-white p-6 text-sm text-muted-foreground">Loading evaluation report...</div>;
  }

  return (
    <div className="report-page space-y-6">
      {error ? (
        <Alert className="border-amber-200 bg-amber-50 no-print">
          <AlertTriangle className="h-4 w-4" />
          <AlertTitle>Unable to load evaluation report</AlertTitle>
          <AlertDescription>{error}</AlertDescription>
        </Alert>
      ) : null}

      {report ? (
        <>
          <Card className="print-card">
            <CardHeader className="gap-4 lg:flex-row lg:items-start lg:justify-between">
              <div>
                <CardTitle className="text-2xl">{metadata?.report_title}</CardTitle>
                <CardDescription className="mt-2 max-w-3xl">{metadata?.report_subtitle}</CardDescription>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Badge variant={badgeForReady(Boolean(readiness?.dataset_ready))}>Dataset Ready</Badge>
                  <Badge variant={badgeForReady(Boolean(readiness?.prediction_ready))}>Prediction Ready</Badge>
                  <Badge variant={badgeForReady(Boolean(readiness?.plan_ready))}>Plan Ready</Badge>
                  <Badge variant={badgeForReady(Boolean(readiness?.report_ready))}>Report Ready</Badge>
                  {metadata?.plan_run_id ? (
                    metadata.is_global_default_plan ? <Badge variant="success">Recommended Default</Badge> : <Badge variant="warning">Custom Plan</Badge>
                  ) : (
                    <Badge variant="secondary">Partial Report</Badge>
                  )}
                </div>
              </div>
              <div className="no-print flex flex-wrap gap-2">
                <Button variant="outline" onClick={() => window.print()}>
                  <Printer />
                  Print / Save PDF
                </Button>
                <Button variant="outline" asChild>
                  <a href={jsonUrl}>
                    <FileJson />
                    Download JSON
                  </a>
                </Button>
                {selectedPlanId ? (
                  <Button variant="outline" asChild>
                    <a href={csvUrl}>
                      <Download />
                      Download Plan CSV
                    </a>
                  </Button>
                ) : null}
                <Button variant="outline" asChild>
                  <Link href="/planner">
                    <Route />
                    Open Planner
                  </Link>
                </Button>
                <Button asChild>
                  <Link href={mapUrl}>
                    <MapPinned />
                    View Plan on Map
                  </Link>
                </Button>
              </div>
            </CardHeader>
            <CardContent>
              <div className="no-print grid gap-3 lg:grid-cols-[minmax(0,1fr)_280px]">
                <label className="text-sm">
                  Enforcement plan
                  <select
                    value={selectedPlanId}
                    onChange={(event) => handlePlanChange(event.target.value)}
                    className="mt-1 h-10 w-full rounded-md border bg-background px-3 text-sm"
                  >
                    <option value="">Recommended context</option>
                    {context?.available_plan_runs.map((plan) => (
                      <option key={plan.id} value={plan.id}>
                        {planLabel(plan)}
                      </option>
                    ))}
                  </select>
                </label>
                <div className="rounded-md border bg-slate-50 p-3 text-sm">
                  <p className="font-medium">{selectedPlan?.is_global_default_plan ? "Recommended Default" : selectedPlan ? "Custom Plan" : "Partial Report"}</p>
                  <p className="mt-1 text-muted-foreground">{metadata?.report_context_reason ?? "No context reason available."}</p>
                </div>
              </div>

              <dl className="mt-4 grid gap-3 text-sm md:grid-cols-2 xl:grid-cols-6">
                <Meta label="Plan ID" value={metadata?.plan_short_id} />
                <Meta label="Prediction Run" value={metadata?.prediction_run_short_id} />
                <Meta label="Dataset" value={metadata?.dataset_short_id} />
                <Meta label="Plan Date" value={metadata?.plan_date} />
                <Meta label="Planning Mode" value={metadata?.planning_mode ? titleize(metadata.planning_mode) : null} />
                <Meta label="Config" value={metadata?.config_hash_short} />
              </dl>
            </CardContent>
          </Card>

          {readiness?.missing_requirements.length ? (
            <Alert className="border-amber-200 bg-amber-50 print-card">
              <AlertTitle>Partial report</AlertTitle>
              <AlertDescription>{readiness.missing_requirements.join(" ")}</AlertDescription>
            </Alert>
          ) : null}

          <Card className="print-card">
            <CardHeader>
              <CardTitle>{report.executive_summary.headline}</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm leading-6 text-muted-foreground">{report.executive_summary.summary_text}</p>
              <ul className="grid gap-2 text-sm md:grid-cols-2">
                {report.executive_summary.key_findings.map((finding) => (
                  <li key={finding} className="rounded-md border bg-slate-50 p-3">{finding}</li>
                ))}
              </ul>
              <p className="rounded-md border bg-white p-3 text-sm font-medium">{report.executive_summary.operational_takeaway}</p>
            </CardContent>
          </Card>

          <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
            <MetricCard title="Records Analyzed" value={formatNumber(report.dataset_summary.cleaned_rows)} description="Cleaned Phase 2 records." icon={FileText} status="success" />
            <MetricCard title="Hidden Bottlenecks Found" value={formatNumber(report.spatial_summary.hidden_bottlenecks)} description="Non-junction grid pressure zones." icon={MapPinned} status="warning" />
            <MetricCard title="Prediction Zones" value={formatNumber(report.prediction_summary.total_predictions)} description="PICS-F scored zones." icon={Sparkles} status="success" />
            <MetricCard title="High-Risk Predictions" value={formatNumber(report.prediction_summary.high_count)} description={`${formatNumber(report.prediction_summary.critical_count)} critical.`} icon={AlertTriangle} status="warning" />
            <MetricCard title="Selected Priority Zones" value={formatNumber(report.enforcement_summary?.selected_items)} description="EPS selected priority zones." icon={ShieldCheck} status={report.enforcement_summary ? "success" : "neutral"} />
            <MetricCard title="Planning Units" value={formatNumber(report.enforcement_summary?.planning_units)} description="Station/time-window groups." icon={Route} status={report.enforcement_summary ? "success" : "neutral"} />
            <MetricCard title="Average EPS" value={formatNumber(report.enforcement_summary?.average_eps, 2)} description="Decision-support priority score." icon={ShieldCheck} status="warning" />
            <MetricCard title="Top Station" value={report.enforcement_summary?.top_station ?? "Not available"} description={report.enforcement_summary?.top_time_window ?? "Generate plan for final context."} icon={MapPinned} status={report.enforcement_summary ? "success" : "neutral"} />
          </div>

          <SummarySections report={report} />
        </>
      ) : (
        <Card>
          <CardHeader>
            <CardTitle>No dataset available</CardTitle>
            <CardDescription>Upload and process a dataset before generating an evaluation report.</CardDescription>
          </CardHeader>
          <CardContent>
            <Button asChild>
              <Link href="/data-quality">Open Data Quality</Link>
            </Button>
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function Meta({ label, value }: { label: string; value?: string | null }) {
  return (
    <div className="rounded-md border bg-slate-50 p-3">
      <dt className="text-xs uppercase tracking-[0.12em] text-muted-foreground">{label}</dt>
      <dd className="mt-1 font-mono font-medium">{value ?? "Not available"}</dd>
    </div>
  );
}

function SummarySections({ report }: { report: EvaluationReport }) {
  return (
    <>
      <div className="grid gap-6 xl:grid-cols-2">
        <Card className="print-card">
          <CardHeader>
            <CardTitle>Dataset & Quality</CardTitle>
            <CardDescription>Quality issues are flagged for transparency and do not automatically remove all affected records.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
            <Value label="Date range" value={`${formatDate(report.dataset_summary.date_start)} to ${formatDate(report.dataset_summary.date_end)}`} />
            <Value label="Cleaned records" value={formatNumber(report.dataset_summary.cleaned_rows)} />
            <Value label="Exploded violations" value={formatNumber(report.dataset_summary.exploded_violation_rows)} />
            <Value label="Valid coordinates" value={formatNumber(report.dataset_summary.valid_coordinate_rows)} />
            <Value label="Quality issues" value={formatNumber(report.data_quality_summary.total_quality_issues)} />
            <Value label="Duplicate flags" value={formatNumber(report.data_quality_summary.duplicate_records)} />
            <div className="sm:col-span-2">
              <ul className="space-y-1 text-muted-foreground">
                {report.data_quality_summary.quality_notes.map((note) => <li key={note}>- {note}</li>)}
              </ul>
            </div>
          </CardContent>
        </Card>

        <Card className="print-card">
          <CardHeader>
            <CardTitle>Spatial Intelligence</CardTitle>
            <CardDescription>{report.spatial_summary.spatial_method_note}</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
            <Value label="Junction hotspots" value={formatNumber(report.spatial_summary.junction_hotspots)} />
            <Value label="Hidden bottlenecks" value={formatNumber(report.spatial_summary.hidden_bottlenecks)} />
            <Value label="Corridors" value={formatNumber(report.spatial_summary.corridors)} />
            <Value label="High-risk junctions" value={formatNumber(report.spatial_summary.high_junction_hotspots)} />
            <Value label="High-risk hidden" value={formatNumber(report.spatial_summary.high_hidden_bottlenecks)} />
            <Value label="High-risk corridors" value={formatNumber(report.spatial_summary.high_corridors)} />
          </CardContent>
        </Card>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card className="print-card">
          <CardHeader>
            <CardTitle>Prediction Intelligence</CardTitle>
            <CardDescription>{report.prediction_summary.prediction_method_note}</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
            <Value label="Prediction date" value={formatDate(report.prediction_summary.prediction_date)} />
            <Value label="Total predictions" value={formatNumber(report.prediction_summary.total_predictions)} />
            <Value label="Average PICS-F" value={formatNumber(report.prediction_summary.average_pics_f, 2)} />
            <Value label="Average confidence" value={formatNumber(report.prediction_summary.average_confidence, 2)} />
            <Value label="Low / Moderate" value={`${formatNumber(report.prediction_summary.low_count)} / ${formatNumber(report.prediction_summary.moderate_count)}`} />
            <Value label="High / Critical" value={`${formatNumber(report.prediction_summary.high_count)} / ${formatNumber(report.prediction_summary.critical_count)}`} />
            <div className="sm:col-span-2 rounded-md border bg-slate-50 p-3">
              <p className="font-medium">Top predicted zone</p>
              <p className="mt-1 text-muted-foreground">{report.prediction_summary.top_prediction?.display_name ?? "Not available"}</p>
            </div>
          </CardContent>
        </Card>

        <Card className="print-card">
          <CardHeader>
            <CardTitle>Enforcement Plan</CardTitle>
            <CardDescription>EPS converts forecasted risk into suggested priority-zone sequences.</CardDescription>
          </CardHeader>
          <CardContent className="grid gap-3 text-sm sm:grid-cols-2">
            {report.enforcement_summary ? (
              <>
                <Value label="Selected zones" value={formatNumber(report.enforcement_summary.selected_items)} />
                <Value label="Planning units" value={formatNumber(report.enforcement_summary.planning_units)} />
                <Value label="Hidden / Junction" value={`${formatNumber(report.enforcement_summary.hidden_grid_items)} / ${formatNumber(report.enforcement_summary.junction_items)}`} />
                <Value label="Average EPS" value={formatNumber(report.enforcement_summary.average_eps, 2)} />
                <Value label="Average PICS-F" value={formatNumber(report.enforcement_summary.average_pics_f, 2)} />
                <Value label="Predicted records" value={formatNumber(report.enforcement_summary.predicted_records_covered, 2)} />
                <p className="sm:col-span-2 rounded-md border bg-slate-50 p-3 text-muted-foreground">{report.enforcement_summary.capacity_note}</p>
              </>
            ) : (
              <p className="sm:col-span-2 rounded-md border border-dashed p-4 text-muted-foreground">
                Enforcement plan is not ready. Generate a Phase 5 enforcement plan to complete the evaluation report.
              </p>
            )}
          </CardContent>
        </Card>
      </div>

      <Card className="print-card">
        <CardHeader>
          <CardTitle>Planning Units</CardTitle>
          <CardDescription>Station-aware and time-window-consistent decision-support groups.</CardDescription>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-2">
          {report.planning_units.length ? report.planning_units.map((unit) => (
            <div key={unit.id} className="rounded-lg border p-3">
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-medium">{unit.unit_label}</p>
                  <p className="text-sm text-muted-foreground">{unit.police_station} - {unit.recommended_time_window_label}</p>
                </div>
                <Badge variant={unit.unit_consistency.includes("Consistent") ? "success" : "warning"}>{unit.unit_consistency}</Badge>
              </div>
              <dl className="mt-3 grid grid-cols-2 gap-2 text-sm">
                <Value label="Items" value={formatNumber(unit.item_count)} />
                <Value label="Hidden / Junction" value={`${unit.hidden_grid_items} / ${unit.junction_items}`} />
                <Value label="Average EPS" value={formatNumber(unit.average_eps, 2)} />
                <Value label="Confidence" value={formatNumber(unit.average_confidence, 2)} />
              </dl>
              <ul className="mt-3 space-y-1 text-sm text-muted-foreground">
                {unit.top_zone_names.slice(0, 3).map((zone, index) => <li key={`${unit.id}-${index}-${zone}`}>- {zone}</li>)}
              </ul>
            </div>
          )) : (
            <div className="rounded-lg border border-dashed p-6 text-sm text-muted-foreground md:col-span-2">No planning units available.</div>
          )}
        </CardContent>
      </Card>

      <PriorityTable items={report.top_priority_items} />

      <Card className="print-card">
        <CardHeader>
          <CardTitle>Hidden Bottleneck Highlight</CardTitle>
          <CardDescription>{report.hidden_bottleneck_summary.why_hidden_bottlenecks_matter}</CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 text-sm sm:grid-cols-2">
            <Value label="Selected hidden bottlenecks" value={formatNumber(report.hidden_bottleneck_summary.selected_hidden_bottlenecks)} />
            <Value label="Selected hidden share" value={formatPercent(report.hidden_bottleneck_summary.selected_hidden_share)} />
          </div>
          <PriorityTable items={report.hidden_bottleneck_summary.top_hidden_items.slice(0, 5)} compact />
        </CardContent>
      </Card>

      <Card className="print-card page-break">
        <CardHeader>
          <CardTitle>Methodology</CardTitle>
        </CardHeader>
        <CardContent className="grid gap-3 md:grid-cols-2">
          {report.methodology.map((section) => (
            <div key={section.title} className="rounded-lg border p-3">
              <p className="font-medium">{section.title}</p>
              <p className="mt-2 text-sm leading-6 text-muted-foreground">{section.description}</p>
              <p className="mt-3 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">Inputs</p>
              <p className="text-sm">{section.inputs.join(", ")}</p>
              <p className="mt-2 text-xs font-semibold uppercase tracking-[0.14em] text-muted-foreground">Outputs</p>
              <p className="text-sm">{section.outputs.join(", ")}</p>
            </div>
          ))}
        </CardContent>
      </Card>

      <div className="grid gap-6 xl:grid-cols-2">
        <Card className="print-card">
          <CardHeader>
            <CardTitle>Responsible Use & Limitations</CardTitle>
          </CardHeader>
          <CardContent>
            <ol className="space-y-2 text-sm text-muted-foreground">
              {report.limitations.map((item, index) => <li key={item}>{index + 1}. {item}</li>)}
            </ol>
          </CardContent>
        </Card>
        <Card className="print-card">
          <CardHeader>
            <CardTitle>Recommended Actions</CardTitle>
          </CardHeader>
          <CardContent>
            <ol className="space-y-2 text-sm text-muted-foreground">
              {report.recommended_actions.map((item, index) => <li key={item}>{index + 1}. {item}</li>)}
            </ol>
          </CardContent>
        </Card>
      </div>
    </>
  );
}

function Value({ label, value }: { label: string; value: string | number | null | undefined }) {
  return (
    <div className="rounded-md border bg-white p-3">
      <dt className="text-xs uppercase tracking-[0.12em] text-muted-foreground">{label}</dt>
      <dd className="mt-1 font-medium">{value ?? "Not available"}</dd>
    </div>
  );
}

function PriorityTable({ items, compact = false }: { items: ReportPriorityItem[]; compact?: boolean }) {
  const table = items.length ? (
    <Table>
      <TableHeader>
        <TableRow>
          <TableHead>Rank</TableHead>
          <TableHead>Zone</TableHead>
          <TableHead>Type</TableHead>
          <TableHead>Unit</TableHead>
          <TableHead>Station</TableHead>
          <TableHead>Time Window</TableHead>
          <TableHead>Priority</TableHead>
          <TableHead>EPS</TableHead>
          <TableHead>PICS-F</TableHead>
          <TableHead>Confidence</TableHead>
          <TableHead>Action</TableHead>
        </TableRow>
      </TableHeader>
      <TableBody>
        {items.map((item) => (
          <TableRow key={item.id}>
            <TableCell className="font-mono">{item.sequence_order ?? item.rank_overall ?? "-"}</TableCell>
            <TableCell>
              <div className="font-medium">{item.display_name}</div>
              <div className="text-xs text-muted-foreground">{item.recommendation_text ?? item.reason_text ?? "No recommendation text."}</div>
            </TableCell>
            <TableCell>{titleize(item.hotspot_type)}</TableCell>
            <TableCell>{item.unit_label ?? "Not assigned"}</TableCell>
            <TableCell>{item.police_station}</TableCell>
            <TableCell>{item.recommended_time_window_label}</TableCell>
            <TableCell><Badge variant={priorityVariant(item.priority_level)}>{titleize(item.priority_level)}</Badge></TableCell>
            <TableCell className="font-mono">{formatNumber(item.eps_score, 2)}</TableCell>
            <TableCell className="font-mono">{formatNumber(item.pics_f_score, 2)}</TableCell>
            <TableCell className="font-mono">{formatNumber(item.confidence_score, 2)}</TableCell>
            <TableCell>{item.action_label}</TableCell>
          </TableRow>
        ))}
      </TableBody>
    </Table>
  ) : (
    <div className="rounded-lg border border-dashed p-6 text-sm text-muted-foreground">No priority zones available.</div>
  );

  if (compact) {
    return <div>{table}</div>;
  }

  return (
    <Card className="print-card">
      <CardHeader>
        <CardTitle>Top Priority Zones</CardTitle>
        <CardDescription>Suggested sequence, priority, and recommendation text for the selected plan.</CardDescription>
      </CardHeader>
      <CardContent>
        {table}
      </CardContent>
    </Card>
  );
}
