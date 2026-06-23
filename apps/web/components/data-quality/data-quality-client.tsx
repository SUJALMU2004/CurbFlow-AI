"use client";

import { ChangeEvent, useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Clock3,
  Columns3,
  Database,
  FileText,
  FileUp,
  GitCompare,
  Grid3X3,
  ListFilter,
  Loader2,
  MapPin,
  RefreshCw,
  Route,
  Rows3,
  ShieldCheck,
  Sparkles,
  TableProperties
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ComposedChart,
  Line,
  LineChart,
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
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { api, ApiError } from "@/lib/api";
import type {
  DatasetListItem,
  DatasetProcessResponse,
  DatasetProfileResponse,
  DatasetUploadResponse,
  EnforcementPlanRunListResponse,
  ProcessingSummaryResponse,
  PredictionSummary,
  QualityIssuesResponse,
  ReportReadiness,
  SpatialGenerationResponse,
  TimeSummaryResponse,
  ValidationSummaryResponse,
  VehicleSummaryResponse,
  ViolationSummaryResponse
} from "@/lib/types";

const ISSUE_PAGE_SIZE = 25;
const CHART_COLORS = ["#2563eb", "#059669", "#f59e0b", "#dc2626", "#0891b2", "#4b5563", "#9333ea"];
const CHART_HEIGHT = 288;

type SummaryState = {
  processing: ProcessingSummaryResponse | null;
  validation: ValidationSummaryResponse | null;
  vehicle: VehicleSummaryResponse | null;
  violation: ViolationSummaryResponse | null;
  time: TimeSummaryResponse | null;
  issues: QualityIssuesResponse | null;
};

type SpatialCounts = {
  junctionHotspots: number;
  hiddenBottlenecks: number;
  corridors: number;
  criticalHotspots: number;
  highHotspots: number;
};

const emptySummaries: SummaryState = {
  processing: null,
  validation: null,
  vehicle: null,
  violation: null,
  time: null,
  issues: null
};

const emptySpatialCounts: SpatialCounts = {
  junctionHotspots: 0,
  hiddenBottlenecks: 0,
  corridors: 0,
  criticalHotspots: 0,
  highHotspots: 0
};

function chooseDefaultDataset(datasets: DatasetListItem[], currentId: string, preferredId?: string): string {
  if (preferredId && datasets.some((dataset) => dataset.id === preferredId)) {
    return preferredId;
  }
  if (currentId && datasets.some((dataset) => dataset.id === currentId)) {
    return currentId;
  }
  const ranked = datasets
    .map((dataset, index) => ({ dataset, index, priority: datasetReadinessPriority(dataset) }))
    .sort((first, second) => second.priority - first.priority || first.index - second.index);
  return ranked[0]?.dataset.id ?? "";
}

function datasetReadinessPriority(dataset: DatasetListItem): number {
  const status = dataset.status.toLowerCase();
  if (status === "processed") return 600;
  if (status === "spatial_ready") return 500;

  const extra = dataset as DatasetListItem & Record<string, unknown>;
  if (
    extra.predictions_ready === true ||
    extra.prediction_ready === true ||
    extra.spatial_ready === true ||
    extra.spatial_intelligence_ready === true ||
    extra.enforcement_plan_ready === true
  ) {
    return 450;
  }

  if (status.endsWith("_ready") || status.includes("processed")) return 350;
  if (status === "profiled") return 100;
  return 0;
}

function formatNumber(value: number | null | undefined): string {
  return (value ?? 0).toLocaleString();
}

function formatPercent(value: number | null | undefined): string {
  return `${Math.round((value ?? 0) * 100)}%`;
}

function formatDate(value: string | null | undefined): string {
  if (!value) {
    return "Unavailable";
  }
  return new Date(value).toLocaleString();
}

function titleize(value: string): string {
  return value.replaceAll("_", " ").replace(/\b\w/g, (letter) => letter.toUpperCase());
}

function toChartData(values: Record<string, number> | null | undefined, limit = 8) {
  return Object.entries(values ?? {})
    .sort((left, right) => right[1] - left[1])
    .slice(0, limit)
    .map(([name, count]) => ({ name: titleize(name), count }));
}

function toHourlyChartData(values: Record<string, number> | null | undefined) {
  return Array.from({ length: 24 }, (_, hour) => ({
    hour: `${hour}:00`,
    count: values?.[String(hour)] ?? 0
  }));
}

function confidenceForStatus(status: string): number {
  const scores: Record<string, number> = {
    approved: 1,
    processing: 0.65,
    created1: 0.6,
    unvalidated: 0.5,
    duplicate: 0.25,
    rejected: 0,
    unknown: 0.4
  };
  return scores[status] ?? 0.4;
}

function toEvidenceChartData(values: Record<string, number> | null | undefined) {
  return Object.entries(values ?? {}).map(([name, count]) => ({
    name: titleize(name),
    count,
    confidence: confidenceForStatus(name)
  }));
}

async function optionalRequest<T>(request: () => Promise<T>): Promise<T | null> {
  try {
    return await request();
  } catch (caught) {
    if (caught instanceof ApiError && caught.status === 404) {
      return null;
    }
    throw caught;
  }
}

export function DataQualityClient() {
  const [file, setFile] = useState<File | null>(null);
  const [datasets, setDatasets] = useState<DatasetListItem[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState("");
  const [uploadResult, setUploadResult] = useState<DatasetUploadResponse | null>(null);
  const [profileResult, setProfileResult] = useState<DatasetProfileResponse | null>(null);
  const [processResult, setProcessResult] = useState<DatasetProcessResponse | null>(null);
  const [spatialResult, setSpatialResult] = useState<SpatialGenerationResponse | null>(null);
  const [spatialCounts, setSpatialCounts] = useState<SpatialCounts>(emptySpatialCounts);
  const [predictionSummary, setPredictionSummary] = useState<PredictionSummary | null>(null);
  const [enforcementPlans, setEnforcementPlans] = useState<EnforcementPlanRunListResponse | null>(null);
  const [reportReadiness, setReportReadiness] = useState<ReportReadiness | null>(null);
  const [summaries, setSummaries] = useState<SummaryState>(emptySummaries);
  const [issueOffset, setIssueOffset] = useState(0);
  const [message, setMessage] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);
  const [profilingId, setProfilingId] = useState<string | null>(null);
  const [processingId, setProcessingId] = useState<string | null>(null);
  const [generatingSpatialId, setGeneratingSpatialId] = useState<string | null>(null);
  const [loadingSummaries, setLoadingSummaries] = useState(false);

  const selectedDataset = useMemo(
    () => datasets.find((dataset) => dataset.id === selectedDatasetId) ?? null,
    [datasets, selectedDatasetId]
  );

  const loadDatasets = useCallback(async (preferredId?: string) => {
    try {
      const response = await api.listDatasets();
      setDatasets(response.items);
      setSelectedDatasetId((currentId) => chooseDefaultDataset(response.items, currentId, preferredId));
    } catch (caught) {
      setDatasets([]);
      setSelectedDatasetId("");
      setMessage(caught instanceof ApiError ? caught.message : "Unable to load datasets.");
    }
  }, []);

  const loadSummaries = useCallback(async (datasetId: string, offset: number) => {
    if (!datasetId) {
      setSummaries(emptySummaries);
      return;
    }

    setLoadingSummaries(true);
    try {
      const [processing, validation, vehicle, violation, time, issues] = await Promise.all([
        optionalRequest(() => api.getProcessingSummary(datasetId)),
        optionalRequest(() => api.getValidationSummary(datasetId)),
        optionalRequest(() => api.getVehicleSummary(datasetId)),
        optionalRequest(() => api.getViolationSummary(datasetId)),
        optionalRequest(() => api.getTimeSummary(datasetId)),
        api.getQualityIssues(datasetId, { limit: ISSUE_PAGE_SIZE, offset })
      ]);
      setSummaries({ processing, validation, vehicle, violation, time, issues });
    } catch (caught) {
      setSummaries(emptySummaries);
      setMessage(caught instanceof ApiError ? caught.message : "Unable to load Phase 2 readiness data.");
    } finally {
      setLoadingSummaries(false);
    }
  }, []);

  const loadSpatialStatus = useCallback(async (datasetId: string) => {
    if (!datasetId) {
      setSpatialCounts(emptySpatialCounts);
      return;
    }
    try {
      const [junctions, hidden, corridors, critical, high] = await Promise.all([
        api.listHotspots({ datasetId, limit: 1 }),
        api.listHiddenBottlenecks({ datasetId, limit: 1 }),
        api.listCorridors({ datasetId, limit: 1 }),
        api.listHotspots({ datasetId, riskLevel: "critical", limit: 1 }),
        api.listHotspots({ datasetId, riskLevel: "high", limit: 1 })
      ]);
      setSpatialCounts({
        junctionHotspots: junctions.total,
        hiddenBottlenecks: hidden.total,
        corridors: corridors.total,
        criticalHotspots: critical.total,
        highHotspots: high.total
      });
    } catch {
      setSpatialCounts(emptySpatialCounts);
    }
  }, []);

  const loadPredictionStatus = useCallback(async (datasetId: string) => {
    if (!datasetId) {
      setPredictionSummary(null);
      return;
    }
    try {
      setPredictionSummary(await api.getPredictionSummary({ datasetId }));
    } catch {
      setPredictionSummary(null);
    }
  }, []);

  const loadEnforcementPlanStatus = useCallback(async (datasetId: string) => {
    if (!datasetId) {
      setEnforcementPlans(null);
      return;
    }
    try {
      setEnforcementPlans(await api.getEnforcementPlans({ datasetId, status: "completed", limit: 1 }));
    } catch {
      setEnforcementPlans(null);
    }
  }, []);

  const loadReportReadiness = useCallback(async (datasetId: string) => {
    if (!datasetId) {
      setReportReadiness(null);
      return;
    }
    try {
      setReportReadiness(await api.getReportReadiness({ datasetId }));
    } catch {
      setReportReadiness(null);
    }
  }, []);

  useEffect(() => {
    loadDatasets();
  }, [loadDatasets]);

  useEffect(() => {
    loadSummaries(selectedDatasetId, issueOffset);
  }, [issueOffset, loadSummaries, selectedDatasetId]);

  useEffect(() => {
    loadSpatialStatus(selectedDatasetId);
  }, [loadSpatialStatus, selectedDatasetId]);

  useEffect(() => {
    loadPredictionStatus(selectedDatasetId);
  }, [loadPredictionStatus, selectedDatasetId]);

  useEffect(() => {
    loadEnforcementPlanStatus(selectedDatasetId);
  }, [loadEnforcementPlanStatus, selectedDatasetId]);

  useEffect(() => {
    loadReportReadiness(selectedDatasetId);
  }, [loadReportReadiness, selectedDatasetId]);

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const selectedFile = event.target.files?.[0] ?? null;
    setFile(selectedFile);
    setUploadResult(null);
    setProfileResult(null);
    setProcessResult(null);
  }

  async function handleUpload() {
    if (!file) {
      setMessage("Choose a CSV file before uploading.");
      return;
    }

    setUploading(true);
    try {
      const response = await api.uploadDataset(file);
      setUploadResult(response);
      setMessage(`${response.filename} uploaded. Profile it before processing.`);
      await loadDatasets(response.dataset_id);
    } catch (caught) {
      setMessage(caught instanceof ApiError ? caught.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  async function handleProfile(datasetId: string) {
    setProfilingId(datasetId);
    try {
      const response = await api.profileDataset(datasetId);
      setProfileResult(response);
      setMessage(`Profile complete: ${formatNumber(response.row_count)} rows detected.`);
      await loadDatasets(datasetId);
    } catch (caught) {
      setMessage(caught instanceof ApiError ? caught.message : "Profiling failed.");
    } finally {
      setProfilingId(null);
    }
  }

  async function handleProcess(datasetId: string) {
    setProcessingId(datasetId);
    setMessage("Processing dataset synchronously. This can take a few minutes for the full evaluator CSV.");
    try {
      const response = await api.processDataset(datasetId);
      setProcessResult(response);
      setSpatialResult(null);
      setIssueOffset(0);
      setMessage(response.message);
      await loadDatasets(datasetId);
      await loadSummaries(datasetId, 0);
      await loadSpatialStatus(datasetId);
    } catch (caught) {
      setMessage(caught instanceof ApiError ? caught.message : "Processing failed.");
    } finally {
      setProcessingId(null);
    }
  }

  async function handleGenerateSpatial(datasetId: string) {
    setGeneratingSpatialId(datasetId);
    setMessage("Generating spatial intelligence from cleaned Phase 2 rows.");
    try {
      const response = await api.generateSpatialIntelligence(datasetId);
      setSpatialResult(response);
      setMessage(response.message);
      await loadDatasets(datasetId);
      await loadSpatialStatus(datasetId);
    } catch (caught) {
      setMessage(caught instanceof ApiError ? caught.message : "Spatial generation failed.");
    } finally {
      setGeneratingSpatialId(null);
    }
  }

  const processingSummary = summaries.processing;
  const vehicleChartData = toChartData(summaries.vehicle?.effective_vehicle_type_counts);
  const violationChartData = toChartData(summaries.violation?.normalized_violation_counts);
  const timeChartData = toHourlyChartData(summaries.time?.hourly_records);
  const evidenceChartData = toEvidenceChartData(summaries.validation?.validation_summary);
  const issuePageEnd = Math.min((summaries.issues?.offset ?? 0) + (summaries.issues?.items.length ?? 0), summaries.issues?.total ?? 0);

  return (
    <div className="flex flex-col gap-6">
      {message ? (
        <Alert className="border-amber-200 bg-amber-50">
          <AlertTitle>Readiness status</AlertTitle>
          <AlertDescription>{message}</AlertDescription>
        </Alert>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-[minmax(0,1fr)_420px]">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <FileUp className="h-5 w-5 text-primary" />
              Dataset Intake
            </CardTitle>
            <CardDescription>
              Upload a CSV, profile it, then run the Phase 2 cleaning pipeline for the selected dataset.
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-5">
            <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_220px]">
              <div className="space-y-2">
                <Label htmlFor="dataset-file">Dataset CSV</Label>
                <Input id="dataset-file" type="file" accept=".csv" onChange={handleFileChange} />
              </div>
              <div className="flex items-end">
                <Button onClick={handleUpload} disabled={uploading} className="w-full">
                  {uploading ? <Loader2 className="animate-spin" /> : <FileUp />}
                  Upload CSV
                </Button>
              </div>
            </div>

            <div className="grid gap-4 lg:grid-cols-[minmax(0,1fr)_auto_auto]">
              <div className="space-y-2">
                <Label htmlFor="dataset-select">Selected dataset</Label>
                <select
                  id="dataset-select"
                  value={selectedDatasetId}
                  onChange={(event) => {
                    setSelectedDatasetId(event.target.value);
                    setIssueOffset(0);
                    setProfileResult(null);
                    setProcessResult(null);
                  }}
                  className="h-10 w-full rounded-md border bg-background px-3 text-sm outline-none focus-visible:ring-2 focus-visible:ring-ring"
                >
                  <option value="">No dataset selected</option>
                  {datasets.map((dataset) => (
                    <option key={dataset.id} value={dataset.id}>
                      {dataset.original_filename} - {dataset.status}
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-end">
                <Button
                  variant="outline"
                  onClick={() => selectedDatasetId && handleProfile(selectedDatasetId)}
                  disabled={!selectedDatasetId || profilingId === selectedDatasetId}
                >
                  {profilingId === selectedDatasetId ? <Loader2 className="animate-spin" /> : <Rows3 />}
                  Profile Dataset
                </Button>
              </div>

              <div className="flex items-end">
                <Button
                  onClick={() => selectedDatasetId && handleProcess(selectedDatasetId)}
                  disabled={!selectedDatasetId || processingId === selectedDatasetId}
                >
                  {processingId === selectedDatasetId ? <Loader2 className="animate-spin" /> : <RefreshCw />}
                  {processingSummary ? "Reprocess Dataset" : "Process Dataset"}
                </Button>
              </div>
            </div>

            {file ? (
              <p className="text-sm text-muted-foreground">Selected upload file: {file.name}</p>
            ) : null}

            {uploadResult ? (
              <Alert className="border-emerald-200 bg-emerald-50">
                <AlertTitle>Upload complete</AlertTitle>
                <AlertDescription>
                  {uploadResult.filename} stored with dataset ID {uploadResult.dataset_id}.
                </AlertDescription>
              </Alert>
            ) : null}
          </CardContent>
        </Card>

        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-1">
          <MetricCard
            title="Selected Status"
            value={selectedDataset?.status ?? "Not Uploaded"}
            description={selectedDataset ? selectedDataset.original_filename : "No persisted CSV selected."}
            icon={Database}
            status={selectedDataset ? "success" : "warning"}
          />
          <MetricCard
            title="Processing State"
            value={processingId ? "Running" : processingSummary ? "Ready" : "Pending"}
            description={processingSummary ? "Phase 2 outputs are available." : "Run Process Dataset after profiling."}
            icon={processingId ? Loader2 : ShieldCheck}
            status={processingSummary ? "success" : "warning"}
          />
        </div>
      </div>

      <div className="grid gap-4 md:grid-cols-3">
        <MetricCard
          title="Profile Rows"
          value={formatNumber(profileResult?.row_count ?? selectedDataset?.row_count)}
          description={profileResult ? `${profileResult.columns.length} columns detected.` : "Latest profiled row count for the selected dataset."}
          icon={Columns3}
          status={selectedDataset?.row_count ? "success" : "warning"}
        />
        <MetricCard
          title="Profile Date Range"
          value={profileResult?.date_min && profileResult.date_max ? "Detected" : "Pending"}
          description={
            profileResult?.date_min && profileResult.date_max
              ? `${formatDate(profileResult.date_min)} to ${formatDate(profileResult.date_max)}`
              : "Profile reads created_datetime when present."
          }
          icon={Clock3}
          status={profileResult?.date_min ? "success" : "neutral"}
        />
        <MetricCard
          title="Latest Process Result"
          value={processResult?.status ?? "None"}
          description={processResult ? `${formatNumber(processResult.cleaned_rows)} cleaned rows.` : "No process result in this session."}
          icon={GitCompare}
          status={processResult?.status === "completed" ? "success" : "neutral"}
        />
      </div>

      <section className="space-y-4">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <h2 className="flex items-center gap-2 text-lg font-semibold">
              <MapPin className="h-5 w-5 text-primary" />
              Phase 3 Spatial Intelligence
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              Build junction hotspots, hidden non-junction grid bottlenecks, corridors, and map layer aggregates from the selected processed dataset.
            </p>
          </div>
          <Button
            onClick={() => selectedDatasetId && handleGenerateSpatial(selectedDatasetId)}
            disabled={!selectedDatasetId || !processingSummary || generatingSpatialId === selectedDatasetId}
          >
            {generatingSpatialId === selectedDatasetId ? <Loader2 className="animate-spin" /> : <RefreshCw />}
            {spatialCounts.junctionHotspots + spatialCounts.hiddenBottlenecks + spatialCounts.corridors > 0 ? "Regenerate Spatial" : "Generate Spatial"}
          </Button>
        </div>
        <div className="grid gap-4 md:grid-cols-5">
          <MetricCard
            title="Junction Hotspots"
            value={formatNumber(spatialResult?.junction_hotspots ?? spatialCounts.junctionHotspots)}
            description="Named junction aggregates ready for map layers."
            icon={MapPin}
            status={spatialCounts.junctionHotspots > 0 || spatialResult ? "success" : "neutral"}
          />
          <MetricCard
            title="Hidden Bottlenecks"
            value={formatNumber(spatialResult?.hidden_bottlenecks ?? spatialCounts.hiddenBottlenecks)}
            description="Non-junction grid clusters with persistence."
            icon={Grid3X3}
            status={spatialCounts.hiddenBottlenecks > 0 || spatialResult ? "success" : "neutral"}
          />
          <MetricCard
            title="Corridors"
            value={formatNumber(spatialResult?.corridors ?? spatialCounts.corridors)}
            description="Corridor groups extracted from locations."
            icon={ListFilter}
            status={spatialCounts.corridors > 0 || spatialResult ? "success" : "neutral"}
          />
          <MetricCard
            title="Critical Zones"
            value={formatNumber(spatialResult?.critical_hotspots ?? spatialCounts.criticalHotspots)}
            description="Critical baseline risk hotspots."
            icon={AlertTriangle}
            status={(spatialResult?.critical_hotspots ?? spatialCounts.criticalHotspots) > 0 ? "critical" : "neutral"}
          />
          <MetricCard
            title="High Zones"
            value={formatNumber(spatialResult?.high_hotspots ?? spatialCounts.highHotspots)}
            description="High baseline risk hotspots."
            icon={BarChart3}
            status={(spatialResult?.high_hotspots ?? spatialCounts.highHotspots) > 0 ? "warning" : "neutral"}
          />
        </div>
      </section>

      <section className="space-y-4">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
          <div>
            <h2 className="flex items-center gap-2 text-lg font-semibold">
              <Sparkles className="h-5 w-5 text-primary" />
              Phase 4 Prediction Intelligence
            </h2>
            <p className="mt-2 text-sm text-muted-foreground">
              Generate the Next Operational Day Forecast after Phase 2 processing and Phase 3 spatial intelligence are complete.
            </p>
          </div>
          <Button asChild variant="outline">
            <Link href="/predictions">
              <Sparkles />
              Open Predictions
            </Link>
          </Button>
          <Button asChild variant="outline">
            <Link href="/planner">
              <Route />
              Open Planner
            </Link>
          </Button>
          <Button asChild variant="outline">
            <Link href="/reports">
              <FileText />
              Open Evaluation Report
            </Link>
          </Button>
        </div>
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          <MetricCard
            title="Phase 2 Processing"
            value={processingSummary ? "Complete" : "Not Complete"}
            description={processingSummary ? `${formatNumber(processingSummary.cleaned_rows)} cleaned rows.` : "Run Process Dataset first."}
            icon={TableProperties}
            status={processingSummary ? "success" : "neutral"}
          />
          <MetricCard
            title="Phase 3 Spatial"
            value={spatialCounts.junctionHotspots + spatialCounts.hiddenBottlenecks > 0 ? "Complete" : "Not Complete"}
            description={`${formatNumber(spatialCounts.junctionHotspots)} junctions and ${formatNumber(spatialCounts.hiddenBottlenecks)} hidden grids.`}
            icon={MapPin}
            status={spatialCounts.junctionHotspots + spatialCounts.hiddenBottlenecks > 0 ? "success" : "neutral"}
          />
          <MetricCard
            title="Phase 4 Predictions"
            value={predictionSummary?.run ? "Generated" : "Not Generated"}
            description={predictionSummary?.run ? `Forecast date ${predictionSummary.run.prediction_date}.` : "Open Predictions to generate the forecast."}
            icon={Sparkles}
            status={predictionSummary?.run ? "success" : "neutral"}
          />
          <MetricCard
            title="Phase 5 Planner"
            value={(enforcementPlans?.total ?? 0) > 0 ? "Generated" : "Not Generated"}
            description={
              enforcementPlans?.items[0]
                ? `${formatNumber(enforcementPlans.items[0].total_selected_items)} recommended zones for ${enforcementPlans.items[0].plan_date}.`
                : "Open Planner after predictions are ready."
            }
            icon={Route}
            status={(enforcementPlans?.total ?? 0) > 0 ? "success" : "neutral"}
          />
          <MetricCard
            title="Phase 6 Evaluation Report"
            value={reportReadiness?.report_ready ? "Ready" : "Not Ready"}
            description={reportReadiness?.report_ready ? "Open the export-ready report." : "Complete predictions and planner for the full report."}
            icon={FileText}
            status={reportReadiness?.report_ready ? "success" : "neutral"}
          />
        </div>
      </section>

      <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <MetricCard
          title="Cleaned Records"
          value={formatNumber(processingSummary?.cleaned_rows)}
          description="Rows inserted into violation_records_cleaned."
          icon={TableProperties}
          status={processingSummary ? "success" : "neutral"}
        />
        <MetricCard
          title="Valid Coordinates"
          value={formatNumber(processingSummary?.records_with_valid_coordinates)}
          description={`${formatNumber(processingSummary?.records_with_invalid_coordinates)} records have missing or invalid coordinates.`}
          icon={MapPin}
          status={processingSummary ? "success" : "neutral"}
        />
        <MetricCard
          title="No-Junction Records"
          value={formatNumber(processingSummary?.no_junction_records)}
          description={`${formatNumber(processingSummary?.named_junction_records)} named-junction records.`}
          icon={ListFilter}
          status="neutral"
        />
        <MetricCard
          title="Evidence Confidence"
          value={formatPercent(processingSummary?.average_evidence_confidence)}
          description={`${formatNumber(processingSummary?.approved_records)} approved, ${formatNumber(processingSummary?.rejected_records)} rejected.`}
          icon={CheckCircle2}
          status={processingSummary ? "success" : "neutral"}
        />
      </div>

      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Clock3 className="h-5 w-5 text-primary" />
              Time Distribution
            </CardTitle>
            <CardDescription>Cleaned records by IST hour.</CardDescription>
          </CardHeader>
          <CardContent className="min-w-0">
            <div className="h-72 min-h-72 min-w-0">
              <ResponsiveContainer width="100%" height={CHART_HEIGHT} minWidth={0}>
                <LineChart data={timeChartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="hour" minTickGap={20} />
                  <YAxis allowDecimals={false} />
                  <Tooltip />
                  <Line type="monotone" dataKey="count" stroke="#2563eb" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <BarChart3 className="h-5 w-5 text-primary" />
              Vehicle Mix
            </CardTitle>
            <CardDescription>Top normalized vehicle types and obstruction readiness.</CardDescription>
          </CardHeader>
          <CardContent className="min-w-0">
            <div className="h-72 min-h-72 min-w-0">
              <ResponsiveContainer width="100%" height={CHART_HEIGHT} minWidth={0}>
                <BarChart data={vehicleChartData} layout="vertical" margin={{ left: 16 }}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis type="number" allowDecimals={false} />
                  <YAxis type="category" dataKey="name" width={120} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#059669" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="h-5 w-5 text-primary" />
              Violation Types
            </CardTitle>
            <CardDescription>Exploded parking violation categories for later scoring.</CardDescription>
          </CardHeader>
          <CardContent className="min-w-0">
            <div className="h-72 min-h-72 min-w-0">
              <ResponsiveContainer width="100%" height={CHART_HEIGHT} minWidth={0}>
                <PieChart>
                  <Pie data={violationChartData} dataKey="count" nameKey="name" outerRadius={96} label>
                    {violationChartData.map((entry, index) => (
                      <Cell key={entry.name} fill={CHART_COLORS[index % CHART_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-primary" />
              Evidence Signals
            </CardTitle>
            <CardDescription>Validation status counts with evidence confidence weights.</CardDescription>
          </CardHeader>
          <CardContent className="min-w-0">
            <div className="h-72 min-h-72 min-w-0">
              <ResponsiveContainer width="100%" height={CHART_HEIGHT} minWidth={0}>
                <ComposedChart data={evidenceChartData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="name" />
                  <YAxis yAxisId="left" allowDecimals={false} />
                  <YAxis yAxisId="right" orientation="right" domain={[0, 1]} />
                  <Tooltip />
                  <Bar yAxisId="left" dataKey="count" fill="#0891b2" radius={[4, 4, 0, 0]} />
                  <Line yAxisId="right" type="monotone" dataKey="confidence" stroke="#dc2626" strokeWidth={2} />
                </ComposedChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Quality Issues</CardTitle>
          <CardDescription>
            One row is stored per meaningful affected record; no-junction is tracked as a flag and summary count.
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap gap-2">
            {Object.entries(summaries.issues?.severity_summary ?? {}).map(([severity, count]) => (
              <Badge
                key={severity}
                variant={severity === "critical" || severity === "high" ? "critical" : severity === "medium" ? "warning" : "secondary"}
              >
                {titleize(severity)}: {formatNumber(count)}
              </Badge>
            ))}
            {loadingSummaries ? (
              <Badge variant="secondary">Loading summaries</Badge>
            ) : null}
          </div>

          <Table>
            <TableHeader>
              <TableRow>
                <TableHead>Row</TableHead>
                <TableHead>Severity</TableHead>
                <TableHead>Issue</TableHead>
                <TableHead>Field</TableHead>
                <TableHead>Raw Value</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {(summaries.issues?.items.length ?? 0) === 0 ? (
                <TableRow>
                  <TableCell colSpan={5} className="h-24 text-center text-muted-foreground">
                    No quality issues available for the selected dataset.
                  </TableCell>
                </TableRow>
              ) : (
                summaries.issues?.items.map((issue) => (
                  <TableRow key={issue.id}>
                    <TableCell className="font-mono">{issue.source_row_number ?? "-"}</TableCell>
                    <TableCell>
                      <Badge variant={issue.issue_severity === "critical" || issue.issue_severity === "high" ? "critical" : issue.issue_severity === "medium" ? "warning" : "secondary"}>
                        {issue.issue_severity}
                      </Badge>
                    </TableCell>
                    <TableCell>
                      <div className="font-medium">{titleize(issue.issue_type)}</div>
                      <div className="text-sm text-muted-foreground">{issue.issue_message}</div>
                    </TableCell>
                    <TableCell>{issue.field_name ?? "-"}</TableCell>
                    <TableCell className="max-w-[360px] truncate text-muted-foreground">{issue.raw_value ?? "-"}</TableCell>
                  </TableRow>
                ))
              )}
            </TableBody>
          </Table>

          <div className="flex flex-wrap items-center justify-between gap-3">
            <p className="text-sm text-muted-foreground">
              Showing {formatNumber(summaries.issues?.offset)} to {formatNumber(issuePageEnd)} of {formatNumber(summaries.issues?.total)} issues.
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                onClick={() => setIssueOffset((current) => Math.max(0, current - ISSUE_PAGE_SIZE))}
                disabled={issueOffset === 0}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                onClick={() => setIssueOffset((current) => current + ISSUE_PAGE_SIZE)}
                disabled={issuePageEnd >= (summaries.issues?.total ?? 0)}
              >
                Next
              </Button>
            </div>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
