import { API_BASE_URL } from "@/lib/env";
import type {
  CorridorListResponse,
  DatasetListItem,
  DatasetProcessResponse,
  DatasetProfileResponse,
  DatasetUploadResponse,
  GeoJsonFeatureCollection,
  EnforcementPlanDetail,
  EnforcementPlanGeoJsonFeatureCollection,
  EnforcementPlanItemListResponse,
  EnforcementPlanRunListResponse,
  EnforcementPlanSummary,
  EnforcementPlanUnit,
  HeatmapResponse,
  HotspotListResponse,
  MapConfigResponse,
  MapProviderResponse,
  MapTokenResponse,
  OverviewResponse,
  PaginatedResponse,
  GeneratePredictionsPayload,
  GeneratePredictionsResponse,
  GenerateEnforcementPlanPayload,
  GenerateEnforcementPlanResponse,
  PredictionDetail,
  PredictionGeoJsonFeatureCollection,
  PredictionListResponse,
  PredictionRun,
  PredictionRunListResponse,
  PredictionSummary,
  ProcessingJobStatus,
  ProcessingSummaryResponse,
  QualityIssuesResponse,
  EvaluationReport,
  ReportContext,
  ReportQueryParams,
  ReportReadiness,
  SpatialGenerationResponse,
  TimeSummaryResponse,
  ValidationSummaryResponse,
  VehicleSummaryResponse,
  ViolationSummaryResponse
} from "@/lib/types";

export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  const headers = new Headers(init?.headers);
  if (init?.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers
    });
  } catch {
    throw new ApiError("Backend is unavailable. Start the FastAPI server to load live data.", 0);
  }

  if (!response.ok) {
    let message = `Request failed with status ${response.status}.`;
    try {
      const payload = (await response.json()) as { detail?: string; message?: string };
      message = payload.detail ?? payload.message ?? message;
    } catch {
      // Keep generic status message when the response is not JSON.
    }
    throw new ApiError(message, response.status);
  }

  return response.json() as Promise<T>;
}

type MapLayerParams = {
  datasetId?: string;
  runId?: string;
  riskLevel?: string;
  riskLevels?: string[];
  limit?: number;
};

function appendMapLayerParams(query: URLSearchParams, params: MapLayerParams) {
  if (params.datasetId) {
    query.set("dataset_id", params.datasetId);
  }
  if (params.runId) {
    query.set("run_id", params.runId);
  }
  if (params.riskLevels?.length) {
    query.set("risk_levels", params.riskLevels.join(","));
    return;
  }
  if (params.riskLevel) {
    query.set("risk_level", params.riskLevel);
  }
}

function appendReportParams(query: URLSearchParams, params: ReportQueryParams = {}) {
  if (params.datasetId) {
    query.set("dataset_id", params.datasetId);
  }
  if (params.predictionRunId) {
    query.set("prediction_run_id", params.predictionRunId);
  }
  if (params.planRunId) {
    query.set("plan_run_id", params.planRunId);
  }
}

function reportQueryString(params: ReportQueryParams = {}) {
  const query = new URLSearchParams();
  appendReportParams(query, params);
  const value = query.toString();
  return value ? `?${value}` : "";
}

export const api = {
  getOverview: () => request<OverviewResponse>("/overview"),
  getReportReadiness: (params: ReportQueryParams = {}) =>
    request<ReportReadiness>(`/reports/readiness${reportQueryString(params)}`),
  getReportContext: (params: ReportQueryParams = {}) =>
    request<ReportContext>(`/reports/context${reportQueryString(params)}`),
  getEvaluationReport: (params: ReportQueryParams = {}) =>
    request<EvaluationReport>(`/reports/evaluation${reportQueryString(params)}`),
  getEvaluationJsonUrl: (params: ReportQueryParams = {}) =>
    `${API_BASE_URL}/reports/evaluation.json${reportQueryString(params)}`,
  getPlanCsvUrl: (params: { planRunId?: string } = {}) => {
    const query = new URLSearchParams();
    if (params.planRunId) {
      query.set("plan_run_id", params.planRunId);
    }
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return `${API_BASE_URL}/reports/enforcement-plan.csv${suffix}`;
  },
  getMapProvider: () => request<MapProviderResponse>("/maps/provider"),
  getMapToken: () => request<MapTokenResponse>("/maps/token"),
  getMapConfig: () => request<MapConfigResponse>("/maps/config"),
  getHotspotGeoJson: (params: MapLayerParams = {}) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 100)
    });
    appendMapLayerParams(query, params);
    return request<GeoJsonFeatureCollection>(`/maps/hotspots.geojson?${query.toString()}`);
  },
  getHiddenBottleneckGeoJson: (params: MapLayerParams = {}) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 100)
    });
    appendMapLayerParams(query, params);
    return request<GeoJsonFeatureCollection>(`/maps/hidden-bottlenecks.geojson?${query.toString()}`);
  },
  getCorridorGeoJson: (params: MapLayerParams = {}) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 100)
    });
    appendMapLayerParams(query, params);
    return request<GeoJsonFeatureCollection>(`/maps/corridors.geojson?${query.toString()}`);
  },
  getHeatmap: (params: MapLayerParams = {}) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 500)
    });
    appendMapLayerParams(query, params);
    return request<HeatmapResponse>(`/maps/heatmap?${query.toString()}`);
  },
  getPredictionGeoJson: (params: MapLayerParams = {}) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 100)
    });
    appendMapLayerParams(query, {
      ...params,
      riskLevels: params.riskLevels ?? ["high", "critical"]
    });
    return request<PredictionGeoJsonFeatureCollection>(`/maps/predictions.geojson?${query.toString()}`);
  },
  getEnforcementPlanGeoJson: (params: { datasetId?: string; planRunId?: string; priorityLevels?: string[]; timeWindow?: string; policeStation?: string; limit?: number } = {}) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 100)
    });
    if (params.datasetId) {
      query.set("dataset_id", params.datasetId);
    }
    if (params.planRunId) {
      query.set("plan_run_id", params.planRunId);
    }
    if (params.priorityLevels?.length) {
      query.set("priority_levels", params.priorityLevels.join(","));
    }
    if (params.timeWindow) {
      query.set("time_window", params.timeWindow);
    }
    if (params.policeStation) {
      query.set("police_station", params.policeStation);
    }
    return request<EnforcementPlanGeoJsonFeatureCollection>(`/maps/enforcement-plan.geojson?${query.toString()}`);
  },
  listDatasets: (limit = 100, offset = 0) =>
    request<PaginatedResponse<DatasetListItem>>(`/datasets?limit=${limit}&offset=${offset}`),
  uploadDataset: (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return request<DatasetUploadResponse>("/datasets/upload", {
      method: "POST",
      body: formData
    });
  },
  profileDataset: (datasetId: string) =>
    request<DatasetProfileResponse>(`/datasets/${datasetId}/profile`, {
      method: "POST"
    }),
  processDataset: (datasetId: string) =>
    request<DatasetProcessResponse>(`/datasets/${datasetId}/process`, {
      method: "POST"
    }),
  generateSpatialIntelligence: (datasetId: string) =>
    request<SpatialGenerationResponse>(`/datasets/${datasetId}/generate-spatial-intelligence`, {
      method: "POST"
    }),
  generatePredictions: (datasetId: string, payload: GeneratePredictionsPayload = {}) =>
    request<GeneratePredictionsResponse>(`/datasets/${datasetId}/generate-predictions`, {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  generateEnforcementPlan: (datasetId: string, payload: GenerateEnforcementPlanPayload = {}) =>
    request<GenerateEnforcementPlanResponse>(`/datasets/${datasetId}/generate-enforcement-plan`, {
      method: "POST",
      body: JSON.stringify(payload)
    }),
  getEnforcementPlans: (params: { datasetId?: string; predictionRunId?: string; status?: string; planningMode?: string; limit?: number; offset?: number } = {}) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 20),
      offset: String(params.offset ?? 0)
    });
    if (params.datasetId) {
      query.set("dataset_id", params.datasetId);
    }
    if (params.predictionRunId) {
      query.set("prediction_run_id", params.predictionRunId);
    }
    if (params.status) {
      query.set("status", params.status);
    }
    if (params.planningMode) {
      query.set("planning_mode", params.planningMode);
    }
    return request<EnforcementPlanRunListResponse>(`/enforcement-plans?${query.toString()}`);
  },
  getEnforcementPlan: (planRunId: string) => request<EnforcementPlanDetail>(`/enforcement-plans/${planRunId}`),
  getEnforcementPlanItems: (
    planRunId: string,
    params: { priorityLevel?: string; hotspotType?: string; policeStation?: string; timeWindow?: string; unitId?: string; limit?: number; offset?: number } = {}
  ) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 50),
      offset: String(params.offset ?? 0)
    });
    if (params.priorityLevel) query.set("priority_level", params.priorityLevel);
    if (params.hotspotType) query.set("hotspot_type", params.hotspotType);
    if (params.policeStation) query.set("police_station", params.policeStation);
    if (params.timeWindow) query.set("time_window", params.timeWindow);
    if (params.unitId) query.set("unit_id", params.unitId);
    return request<EnforcementPlanItemListResponse>(`/enforcement-plans/${planRunId}/items?${query.toString()}`);
  },
  getEnforcementPlanUnits: (planRunId: string) => request<EnforcementPlanUnit[]>(`/enforcement-plans/${planRunId}/units`),
  getEnforcementPlanSummary: (planRunId: string) => request<EnforcementPlanSummary>(`/enforcement-plans/${planRunId}/summary`),
  listPredictionRuns: (params: { datasetId?: string; status?: string; limit?: number; offset?: number } = {}) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 20),
      offset: String(params.offset ?? 0)
    });
    if (params.datasetId) {
      query.set("dataset_id", params.datasetId);
    }
    if (params.status) {
      query.set("status", params.status);
    }
    return request<PredictionRunListResponse>(`/prediction-runs?${query.toString()}`);
  },
  getPredictionRun: (runId: string) => request<PredictionRun>(`/prediction-runs/${runId}`),
  getPredictionSummary: (params: { datasetId?: string; runId?: string } = {}) => {
    const query = new URLSearchParams();
    if (params.datasetId) {
      query.set("dataset_id", params.datasetId);
    }
    if (params.runId) {
      query.set("run_id", params.runId);
    }
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return request<PredictionSummary>(`/predictions/summary${suffix}`);
  },
  getPredictions: (
    params: {
      datasetId?: string;
      runId?: string;
      hotspotType?: string;
      riskLevel?: string;
      riskLevels?: string[];
      confidenceLabel?: string;
      policeStation?: string;
      limit?: number;
      offset?: number;
      sortBy?: string;
      sortOrder?: "asc" | "desc";
    } = {}
  ) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 50),
      offset: String(params.offset ?? 0),
      sort_by: params.sortBy ?? "rank_overall",
      sort_order: params.sortOrder ?? "asc"
    });
    if (params.datasetId) {
      query.set("dataset_id", params.datasetId);
    }
    if (params.runId) {
      query.set("run_id", params.runId);
    }
    if (params.hotspotType) {
      query.set("hotspot_type", params.hotspotType);
    }
    if (params.riskLevels?.length) {
      query.set("risk_levels", params.riskLevels.join(","));
    } else if (params.riskLevel) {
      query.set("risk_level", params.riskLevel);
    }
    if (params.confidenceLabel) {
      query.set("confidence_label", params.confidenceLabel);
    }
    if (params.policeStation) {
      query.set("police_station", params.policeStation);
    }
    return request<PredictionListResponse>(`/predictions?${query.toString()}`);
  },
  getPredictionDetail: (predictionId: string) => request<PredictionDetail>(`/predictions/${predictionId}`),
  listHotspots: (
    params: { datasetId?: string; riskLevel?: string; policeStation?: string; limit?: number; offset?: number } = {}
  ) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 50),
      offset: String(params.offset ?? 0)
    });
    if (params.datasetId) {
      query.set("dataset_id", params.datasetId);
    }
    if (params.riskLevel) {
      query.set("risk_level", params.riskLevel);
    }
    if (params.policeStation) {
      query.set("police_station", params.policeStation);
    }
    return request<HotspotListResponse>(`/hotspots?${query.toString()}`);
  },
  listHiddenBottlenecks: (
    params: { datasetId?: string; riskLevel?: string; policeStation?: string; limit?: number; offset?: number } = {}
  ) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 50),
      offset: String(params.offset ?? 0)
    });
    if (params.datasetId) {
      query.set("dataset_id", params.datasetId);
    }
    if (params.riskLevel) {
      query.set("risk_level", params.riskLevel);
    }
    if (params.policeStation) {
      query.set("police_station", params.policeStation);
    }
    return request<HotspotListResponse>(`/hidden-bottlenecks?${query.toString()}`);
  },
  listCorridors: (
    params: { datasetId?: string; riskLevel?: string; limit?: number; offset?: number } = {}
  ) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 50),
      offset: String(params.offset ?? 0)
    });
    if (params.datasetId) {
      query.set("dataset_id", params.datasetId);
    }
    if (params.riskLevel) {
      query.set("risk_level", params.riskLevel);
    }
    return request<CorridorListResponse>(`/corridors?${query.toString()}`);
  },
  getProcessingJob: (jobId: string) =>
    request<ProcessingJobStatus>(`/processing-jobs/${jobId}`),
  getProcessingSummary: (datasetId: string) =>
    request<ProcessingSummaryResponse>(`/datasets/${datasetId}/processing-summary`),
  getValidationSummary: (datasetId: string) =>
    request<ValidationSummaryResponse>(`/datasets/${datasetId}/validation-summary`),
  getVehicleSummary: (datasetId: string) =>
    request<VehicleSummaryResponse>(`/datasets/${datasetId}/vehicle-summary`),
  getViolationSummary: (datasetId: string) =>
    request<ViolationSummaryResponse>(`/datasets/${datasetId}/violation-summary`),
  getTimeSummary: (datasetId: string) =>
    request<TimeSummaryResponse>(`/datasets/${datasetId}/time-summary`),
  getQualityIssues: (
    datasetId: string,
    params: { limit?: number; offset?: number; issueType?: string; issueSeverity?: string } = {}
  ) => {
    const query = new URLSearchParams({
      limit: String(params.limit ?? 50),
      offset: String(params.offset ?? 0)
    });
    if (params.issueType) {
      query.set("issue_type", params.issueType);
    }
    if (params.issueSeverity) {
      query.set("issue_severity", params.issueSeverity);
    }
    return request<QualityIssuesResponse>(`/datasets/${datasetId}/quality-issues?${query.toString()}`);
  }
};
