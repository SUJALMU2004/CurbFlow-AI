export type HealthResponse = {
  status: string;
  service: string;
  version: string;
  environment: string;
};

export type OverviewResponse = {
  total_records: number;
  datasets_uploaded: number;
  critical_hotspots: number;
  high_hotspots: number;
  junction_hotspots: number;
  hidden_bottlenecks: number;
  corridors: number;
  predictions_ready: boolean;
  prediction_status?: string;
  prediction_forecast_date?: string | null;
  predicted_high_risk_zones?: number;
  predicted_critical_zones?: number;
  top_predicted_zone?: string | null;
  average_prediction_confidence?: number;
  enforcement_plan_ready?: boolean;
  enforcement_plan_status?: string;
  enforcement_plan_date?: string | null;
  enforcement_recommended_zones?: number;
  enforcement_planning_units?: number;
  enforcement_top_police_station?: string | null;
  enforcement_top_time_window?: string | null;
  enforcement_average_eps?: number;
  map_provider: string;
  map_configured: boolean;
  dataset_status: string;
  latest_dataset_status: string;
  cleaned_records: number;
  named_junction_records: number;
  no_junction_records: number;
  average_evidence_confidence: number;
};

export type MapProviderResponse = {
  provider: string;
  configured: boolean;
  message: string;
};

export type MapTokenResponse = {
  provider: string;
  configured: boolean;
  access_token: string | null;
  expires_at: string | null;
  deprecated?: boolean;
  message?: string | null;
};

export type MapConfigResponse = {
  provider: string;
  configured: boolean;
  sdkVersion: string;
  layer: string;
  staticKeyAvailable: boolean;
  message: string;
};

export type DatasetUploadResponse = {
  dataset_id: string;
  filename: string;
  file_size_bytes: number;
  status: string;
};

export type DatasetListItem = {
  id: string;
  name: string;
  original_filename: string;
  file_size_bytes: number;
  row_count: number | null;
  status: string;
  created_at: string;
  updated_at: string | null;
};

export type PaginatedResponse<T> = {
  total: number;
  limit: number;
  offset: number;
  items: T[];
};

export type DatasetProfileResponse = {
  dataset_id: string;
  status: string;
  row_count: number;
  columns: string[];
  date_min: string | null;
  date_max: string | null;
};

export type DatasetProcessResponse = {
  dataset_id: string;
  job_id: string;
  status: string;
  processed_rows: number | null;
  cleaned_rows: number | null;
  invalid_rows: number | null;
  message: string;
};

export type SpatialGenerationResponse = {
  dataset_id: string;
  status: string;
  junction_hotspots: number;
  hidden_bottlenecks: number;
  corridors: number;
  critical_hotspots: number;
  high_hotspots: number;
  message: string;
};

export type ProcessingJobStatus = {
  job_id: string;
  dataset_id: string;
  job_type: string;
  status: string;
  progress_percent: number;
  message: string | null;
  started_at: string | null;
  completed_at: string | null;
  error_message: string | null;
};

export type ProcessingSummaryResponse = {
  dataset_id: string;
  total_rows: number;
  processed_rows: number;
  cleaned_rows: number;
  invalid_rows: number;
  records_with_valid_coordinates: number;
  records_with_invalid_coordinates: number;
  records_with_missing_timestamp: number;
  records_with_missing_vehicle_type: number;
  records_with_missing_violation_type: number;
  date_min_utc: string | null;
  date_max_utc: string | null;
  date_min_ist: string | null;
  date_max_ist: string | null;
  named_junction_records: number;
  no_junction_records: number;
  unique_police_stations: number;
  unique_junctions: number;
  unique_vehicle_types: number;
  unique_effective_vehicle_types: number;
  unique_anonymized_vehicles: number;
  unique_devices: number;
  unique_created_by_users: number;
  approved_records: number;
  rejected_records: number;
  unvalidated_records: number;
  duplicate_records: number;
  processing_records: number;
  scita_sent_records: number;
  scita_not_sent_records: number;
  scita_unknown_records: number;
  multi_violation_records: number;
  single_violation_records: number;
  vehicle_type_correction_count: number;
  vehicle_type_correction_rate: number;
  average_evidence_confidence: number;
  average_vehicle_obstruction: number;
  average_violation_severity: number;
  summary_json: Record<string, unknown> | null;
};

export type ValidationSummaryResponse = {
  dataset_id: string;
  validation_summary: Record<string, number>;
  average_evidence_confidence: number;
  approved_records: number;
  rejected_records: number;
  unvalidated_records: number;
  duplicate_records: number;
  processing_records: number;
};

export type VehicleSummaryResponse = {
  dataset_id: string;
  raw_vehicle_type_counts: Record<string, number>;
  effective_vehicle_type_counts: Record<string, number>;
  updated_vehicle_type_available: number;
  vehicle_type_correction_count: number;
  vehicle_type_correction_rate: number;
  average_obstruction_score: number;
  obstruction_score_by_vehicle_type: Record<string, number>;
};

export type ViolationSummaryResponse = {
  dataset_id: string;
  normalized_violation_counts: Record<string, number>;
  severity_distribution: Record<string, number>;
  single_violation_records: number;
  multi_violation_records: number;
  top_violation_combinations: Array<Record<string, unknown>>;
};

export type TimeSummaryResponse = {
  dataset_id: string;
  hourly_records: Record<string, number>;
  time_window_records: Record<string, number>;
  day_of_week_records: Record<string, number>;
  monthly_records: Record<string, number>;
};

export type QualityIssue = {
  id: string;
  dataset_id: string;
  cleaned_record_id: string | null;
  source_row_number: number | null;
  issue_type: string;
  issue_severity: string;
  issue_message: string;
  field_name: string | null;
  raw_value: string | null;
  created_at: string;
};

export type QualityIssuesResponse = {
  total: number;
  limit: number;
  offset: number;
  items: QualityIssue[];
  issue_summary: Record<string, number>;
  severity_summary: Record<string, number>;
};

export type TopSummaryItem = {
  type: string;
  count: number;
  share: number;
};

export type HotspotListItem = {
  id: string;
  hotspot_key: string;
  hotspot_type: string;
  display_name: string;
  police_station: string | null;
  junction_name: string | null;
  corridor_name: string | null;
  grid_id: string | null;
  total_records: number;
  active_days: number;
  records_per_active_day: number;
  baseline_risk_score: number;
  risk_level: string;
  latitude: number | null;
  longitude: number | null;
  morning_peak_share: number;
  top_vehicle_types: TopSummaryItem[] | null;
  top_violation_types: TopSummaryItem[] | null;
};

export type HotspotDetailResponse = HotspotListItem & {
  grid_resolution: string | null;
  first_seen_date: string | null;
  last_seen_date: string | null;
  avg_vehicle_obstruction: number;
  avg_violation_severity: number;
  avg_evidence_confidence: number;
  morning_peak_records: number;
  weekend_records: number;
  weekend_share: number;
  multi_violation_records: number;
  multi_violation_share: number;
  repeat_vehicle_count: number;
  repeat_vehicle_share: number;
  approved_records: number;
  rejected_records: number;
  unvalidated_records: number;
  time_window_summary: Record<string, number> | null;
  day_of_week_summary: Record<string, number> | null;
  score_breakdown: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
};

export type HotspotListResponse = {
  items: HotspotListItem[];
  total: number;
  limit: number;
  offset: number;
};

export type CorridorListItem = {
  id: string;
  corridor_key: string;
  corridor_name: string;
  police_stations: string[] | null;
  total_records: number;
  active_days: number;
  records_per_active_day: number;
  hidden_grid_count: number;
  junction_hotspot_count: number;
  corridor_risk_score: number;
  risk_level: string;
  centroid_latitude: number | null;
  centroid_longitude: number | null;
};

export type CorridorDetailResponse = CorridorListItem & {
  avg_vehicle_obstruction: number;
  avg_violation_severity: number;
  avg_evidence_confidence: number;
  morning_peak_records: number;
  morning_peak_share: number;
  weekend_records: number;
  weekend_share: number;
  top_vehicle_types: TopSummaryItem[] | null;
  top_violation_types: TopSummaryItem[] | null;
  time_window_summary: Record<string, number> | null;
  score_breakdown: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
};

export type CorridorListResponse = {
  items: CorridorListItem[];
  total: number;
  limit: number;
  offset: number;
};

export type GeoJsonFeatureCollection = {
  type: "FeatureCollection";
  features: Array<{
    type: "Feature";
    id?: string;
    geometry: {
      type: "Point" | "Polygon";
      coordinates: unknown;
    };
    properties: Record<string, unknown>;
  }>;
};

export type HeatmapPoint = {
  lat: number;
  lng: number;
  weight: number;
  risk_level: string;
  display_name: string;
};

export type HeatmapResponse = {
  points: HeatmapPoint[];
};

export type PredictionRun = {
  id: string;
  dataset_id: string;
  run_type: string;
  model_name: string;
  model_version: string;
  prediction_date: string;
  horizon_days: number;
  status: string;
  message: string | null;
  error_message: string | null;
  spatial_hotspots_count: number;
  eligible_hotspots_count: number;
  feature_rows_count: number;
  predictions_count: number;
  low_risk_count: number;
  moderate_risk_count: number;
  high_risk_count: number;
  critical_risk_count: number;
  avg_pics_f_score: number;
  avg_confidence_score: number;
  train_start_date: string | null;
  train_end_date: string | null;
  validation_start_date: string | null;
  validation_end_date: string | null;
  metrics_json: Record<string, unknown> | null;
  config_json: Record<string, unknown> | null;
  started_at: string;
  completed_at: string | null;
  created_at: string;
};

export type PredictionBacktestMetrics = {
  id: string | null;
  run_id: string | null;
  evaluation_start_date: string | null;
  evaluation_end_date: string | null;
  validation_days: number;
  mae: number | null;
  rmse: number | null;
  median_absolute_error: number | null;
  mean_absolute_percentage_error: number | null;
  precision_at_10: number | null;
  precision_at_25: number | null;
  precision_at_50: number | null;
  recall_at_25: number | null;
  high_risk_precision: number | null;
  high_risk_recall: number | null;
  metrics_json: Record<string, unknown> | null;
};

export type PredictionRunListResponse = {
  items: PredictionRun[];
  total: number;
  limit: number;
  offset: number;
};

export type GeneratePredictionsPayload = {
  prediction_date?: string;
  horizon_days?: number;
  force?: boolean;
  run_backtest?: boolean;
};

export type GeneratePredictionsResponse = {
  run_id: string;
  dataset_id: string;
  status: string;
  prediction_date: string;
  horizon_days: number;
  eligible_hotspots_count: number;
  feature_rows_count: number;
  predictions_count: number;
  low_risk_count: number;
  moderate_risk_count: number;
  high_risk_count: number;
  critical_risk_count: number;
  avg_pics_f_score: number;
  avg_confidence_score: number;
  message: string;
};

export type PeakWindowPrediction = {
  window: string;
  label: string;
  probability: number;
};

export type ScoreBreakdown = Record<string, number | Record<string, number>>;
export type ConfidenceBreakdown = Record<string, number>;

export type PredictionListItem = {
  id: string;
  run_id: string;
  dataset_id: string;
  spatial_hotspot_id: string;
  prediction_date: string;
  hotspot_type: string;
  hotspot_key: string;
  display_name: string;
  police_station: string | null;
  latitude: number | null;
  longitude: number | null;
  baseline_risk_score: number;
  baseline_risk_level: string | null;
  predicted_record_count: number;
  predicted_risk_score: number;
  pics_f_score: number;
  predicted_risk_level: string;
  confidence_score: number;
  confidence_label: string;
  predicted_peak_windows: PeakWindowPrediction[] | null;
  top_peak_window: string | null;
  top_peak_window_label: string | null;
  top_peak_window_probability: number;
  recommendation_text: string | null;
  rank_overall: number | null;
  rank_within_type: number | null;
  rank_within_police_station: number | null;
};

export type PredictionDetail = PredictionListItem & {
  horizon_days: number;
  score_breakdown: ScoreBreakdown | null;
  confidence_breakdown: ConfidenceBreakdown | null;
  explanation_json: Record<string, unknown> | null;
  explanation_text: string | null;
  created_at: string;
};

export type PredictionListResponse = {
  items: PredictionListItem[];
  total: number;
  limit: number;
  offset: number;
};

export type PredictionSummary = {
  run: PredictionRun | null;
  high_risk_count: number;
  critical_risk_count: number;
  top_prediction: PredictionListItem | null;
  top_hidden_bottleneck: PredictionListItem | null;
  average_confidence: number;
  backtest: PredictionBacktestMetrics | null;
};

export type PredictionGeoJsonFeatureCollection = GeoJsonFeatureCollection;

export type PlannerConfig = {
  prediction_run_id?: string | null;
  planning_mode?: "balanced" | "risk_first" | "hidden_bottleneck_first" | "high_confidence_first";
  risk_levels?: string[];
  max_items?: number;
  planning_units?: number;
  max_items_per_unit?: number;
  include_hidden_bottlenecks?: boolean;
  hidden_min_share?: number;
  min_confidence_score?: number;
  police_station?: string | null;
  time_windows?: string[];
  allow_moderate_fallback?: boolean;
};

export type GenerateEnforcementPlanPayload = PlannerConfig & {
  force?: boolean;
};

export type GenerateEnforcementPlanResponse = {
  plan_run_id: string;
  dataset_id: string;
  prediction_run_id: string;
  status: string;
  plan_date: string;
  planning_mode: string;
  config_hash: string;
  effective_max_items: number;
  planning_units_created: number;
  total_selected_items: number;
  junction_items: number;
  hidden_grid_items: number;
  urgent_priority_items: number;
  high_priority_items: number;
  priority_watch_items: number;
  monitor_items: number;
  predicted_records_covered: number;
  average_eps: number;
  average_pics_f: number;
  average_confidence: number;
  top_police_station: string | null;
  top_time_window_label: string | null;
  message: string;
};

export type EnforcementPlanRun = {
  id: string;
  dataset_id: string;
  prediction_run_id: string;
  planner_name: string;
  planner_version: string;
  plan_date: string;
  planning_mode: string;
  config_hash: string;
  status: string;
  message: string | null;
  error_message: string | null;
  config_json: Record<string, unknown> | null;
  summary_json: Record<string, unknown> | null;
  max_items: number;
  effective_max_items: number;
  planning_units_requested: number;
  max_items_per_unit: number;
  planning_units_created: number;
  total_selected_items: number;
  junction_items: number;
  hidden_grid_items: number;
  urgent_priority_items: number;
  high_priority_items: number;
  priority_watch_items: number;
  monitor_items: number;
  predicted_records_covered: number;
  average_eps: number;
  average_pics_f: number;
  average_confidence: number;
  top_police_station: string | null;
  top_time_window: string | null;
  top_time_window_label: string | null;
  started_at: string;
  completed_at: string | null;
  created_at: string;
};

export type EnforcementPlanUnit = {
  id: string;
  plan_run_id: string;
  dataset_id: string;
  prediction_run_id: string;
  unit_number: number;
  unit_label: string;
  police_station: string;
  recommended_time_window: string;
  recommended_time_window_label: string;
  item_count: number;
  predicted_records_covered: number;
  total_eps: number;
  average_eps: number;
  average_pics_f: number;
  average_confidence: number;
  top_zone_names: string[] | null;
  created_at: string;
};

export type EnforcementPlanItem = {
  id: string;
  plan_run_id: string;
  plan_unit_id: string | null;
  dataset_id: string;
  prediction_run_id: string;
  prediction_id: string;
  spatial_hotspot_id: string;
  plan_date: string;
  hotspot_type: string;
  display_name: string;
  police_station: string;
  latitude: number | null;
  longitude: number | null;
  eps_score: number;
  priority_level: string;
  priority_label: string;
  pics_f_score: number;
  predicted_record_count: number;
  confidence_score: number;
  baseline_risk_score: number;
  recommended_time_window: string;
  recommended_time_window_label: string;
  secondary_time_window: string | null;
  secondary_time_window_label: string | null;
  action_type: string;
  action_label: string;
  reason_json: Record<string, unknown> | null;
  reason_text: string | null;
  recommendation_text: string | null;
  rank_overall: number | null;
  rank_within_unit: number | null;
  sequence_order: number | null;
  created_at: string;
};

export type EnforcementPlanRunListResponse = {
  items: EnforcementPlanRun[];
  total: number;
  limit: number;
  offset: number;
};

export type EnforcementPlanItemListResponse = {
  items: EnforcementPlanItem[];
  total: number;
  limit: number;
  offset: number;
};

export type EnforcementPlanDetail = {
  run: EnforcementPlanRun;
  units: EnforcementPlanUnit[];
  top_items: EnforcementPlanItem[];
};

export type EnforcementPlanSummary = {
  run: EnforcementPlanRun | null;
  priority_summary: Record<string, number>;
  station_summary: Record<string, number>;
  time_window_summary: Record<string, number>;
  hotspot_type_summary: Record<string, number>;
  predicted_records_covered: number;
  average_eps: number;
  average_confidence: number;
};

export type EnforcementPlanGeoJsonFeatureCollection = GeoJsonFeatureCollection;

export type ReportQueryParams = {
  datasetId?: string;
  predictionRunId?: string;
  planRunId?: string;
};

export type ReportContextIds = {
  dataset_id: string | null;
  prediction_run_id: string | null;
  plan_run_id: string | null;
  selection_reason: string | null;
};

export type ReportDatasetOption = {
  id: string;
  name: string;
  status: string;
};

export type ReportPredictionRunOption = {
  id: string;
  dataset_id: string;
  prediction_date: string;
  status: string;
  predictions_count: number;
  created_at: string;
  completed_at: string | null;
};

export type ReportPlanRunOption = {
  id: string;
  short_id: string;
  planning_mode: string;
  plan_date: string;
  status: string;
  total_selected_items: number;
  planning_units_created: number;
  top_police_station: string | null;
  top_time_window_label: string | null;
  created_at: string;
  completed_at: string | null;
  is_global_default_plan: boolean;
  is_balanced_plan: boolean;
  is_custom_plan: boolean;
  is_recommended_default: boolean;
  selection_reason: string | null;
};

export type ReportReadiness = {
  dataset_ready: boolean;
  spatial_ready: boolean;
  prediction_ready: boolean;
  plan_ready: boolean;
  report_ready: boolean;
  missing_requirements: string[];
  recommended_context: ReportContextIds;
};

export type ReportContext = {
  recommended_default_context: ReportContextIds;
  latest_dataset: ReportDatasetOption | null;
  latest_completed_prediction_run: ReportPredictionRunOption | null;
  latest_completed_global_default_plan: ReportPlanRunOption | null;
  latest_completed_balanced_plan: ReportPlanRunOption | null;
  latest_completed_plan: ReportPlanRunOption | null;
  available_prediction_runs: ReportPredictionRunOption[];
  available_plan_runs: ReportPlanRunOption[];
};

export type ReportMetadata = {
  report_title: string;
  report_subtitle: string;
  generated_at: string;
  dataset_id: string | null;
  dataset_name: string | null;
  dataset_status: string | null;
  prediction_run_id: string | null;
  plan_run_id: string | null;
  plan_date: string | null;
  prediction_date: string | null;
  planning_mode: string | null;
  planner_version: string | null;
  config_hash_short: string | null;
  plan_short_id: string | null;
  prediction_run_short_id: string | null;
  dataset_short_id: string | null;
  report_context_reason: string | null;
  is_global_default_plan: boolean;
  is_custom_plan: boolean;
};

export type ExecutiveSummary = {
  headline: string;
  summary_text: string;
  key_findings: string[];
  operational_takeaway: string;
};

export type DatasetSummary = {
  dataset_id: string | null;
  dataset_name: string | null;
  status: string | null;
  uploaded_at: string | null;
  processed_at: string | null;
  date_start: string | null;
  date_end: string | null;
  raw_rows: number | null;
  cleaned_rows: number | null;
  exploded_violation_rows: number | null;
  valid_coordinate_rows: number | null;
  duplicate_records_flagged: number | null;
  quality_issue_count: number | null;
  police_station_count: number | null;
  vehicle_type_count: number | null;
  violation_type_count: number | null;
};

export type DataQualitySummary = {
  total_quality_issues: number | null;
  duplicate_records: number | null;
  invalid_coordinates: number | null;
  unknown_vehicle_types: number | null;
  missing_police_station: number | null;
  missing_junction_name: number | null;
  quality_issue_breakdown: Array<{ issue_type: string; count: number; severity: string | null }>;
  quality_notes: string[];
};

export type SpatialTopItem = {
  display_name: string;
  hotspot_type: string;
  risk_score: number;
  risk_level: string;
  record_count: number;
  police_station: string | null;
  latitude: number | null;
  longitude: number | null;
};

export type SpatialSummary = {
  junction_hotspots: number;
  hidden_bottlenecks: number;
  corridors: number;
  high_junction_hotspots: number;
  high_hidden_bottlenecks: number;
  high_corridors: number;
  critical_junction_hotspots: number;
  critical_hidden_bottlenecks: number;
  top_junction_hotspots: SpatialTopItem[];
  top_hidden_bottlenecks: SpatialTopItem[];
  spatial_method_note: string;
};

export type ReportPredictionTopItem = {
  display_name: string;
  hotspot_type: string;
  predicted_risk_level: string;
  pics_f_score: number;
  confidence_score: number;
  predicted_record_count: number;
  police_station: string | null;
  recommended_time_window_label: string | null;
};

export type ReportPredictionSummary = {
  prediction_run_id: string | null;
  prediction_date: string | null;
  status: string | null;
  total_predictions: number | null;
  risk_counts: Record<string, number>;
  low_count: number;
  moderate_count: number;
  high_count: number;
  critical_count: number;
  average_pics_f: number | null;
  average_confidence: number | null;
  top_prediction: ReportPredictionTopItem | null;
  top_hidden_prediction: ReportPredictionTopItem | null;
  backtest_metrics: Record<string, number | string | null> | null;
  prediction_method_note: string;
};

export type EnforcementReportSummary = {
  plan_run_id: string;
  plan_date: string;
  planning_mode: string;
  planner_version: string;
  config_hash_short: string;
  status: string;
  selected_items: number;
  planning_units: number;
  hidden_grid_items: number;
  junction_items: number;
  priority_counts: Record<string, number>;
  average_eps: number;
  average_pics_f: number;
  average_confidence: number;
  predicted_records_covered: number;
  top_station: string | null;
  top_time_window: string | null;
  capacity_note: string;
  is_global_default_plan: boolean;
  is_custom_plan: boolean;
};

export type ReportPlanningUnit = {
  id: string;
  unit_number: number;
  unit_label: string;
  police_station: string;
  recommended_time_window: string;
  recommended_time_window_label: string;
  item_count: number;
  hidden_grid_items: number;
  junction_items: number;
  average_eps: number;
  average_pics_f: number;
  average_confidence: number;
  predicted_records_covered: number;
  top_zone_names: string[];
  unit_consistency: string;
};

export type ReportPriorityItem = {
  id: string;
  rank_overall: number | null;
  unit_number: number | null;
  unit_label: string | null;
  rank_within_unit: number | null;
  sequence_order: number | null;
  display_name: string;
  hotspot_type: string;
  is_hidden_bottleneck: boolean;
  police_station: string;
  recommended_time_window: string;
  recommended_time_window_label: string;
  priority_level: string;
  eps_score: number;
  pics_f_score: number;
  confidence_score: number;
  predicted_record_count: number;
  action_type: string;
  action_label: string;
  recommendation_text: string | null;
  reason_text: string | null;
  latitude: number | null;
  longitude: number | null;
  prediction_id: string;
  spatial_hotspot_id: string;
  plan_item_id: string;
};

export type HiddenBottleneckReportSummary = {
  selected_hidden_bottlenecks: number;
  selected_hidden_share: number;
  top_hidden_items: ReportPriorityItem[];
  why_hidden_bottlenecks_matter: string;
};

export type MethodologySection = {
  title: string;
  description: string;
  inputs: string[];
  outputs: string[];
};

export type ReportDataLineage = {
  dataset_id: string | null;
  prediction_run_id: string | null;
  plan_run_id: string | null;
  source_tables: string[];
  privacy_note: string;
};

export type EvaluationReport = {
  report_metadata: ReportMetadata;
  executive_summary: ExecutiveSummary;
  dataset_summary: DatasetSummary;
  data_quality_summary: DataQualitySummary;
  spatial_summary: SpatialSummary;
  prediction_summary: ReportPredictionSummary;
  enforcement_summary: EnforcementReportSummary | null;
  planning_units: ReportPlanningUnit[];
  top_priority_items: ReportPriorityItem[];
  hidden_bottleneck_summary: HiddenBottleneckReportSummary;
  methodology: MethodologySection[];
  limitations: string[];
  recommended_actions: string[];
  data_lineage: ReportDataLineage;
  readiness: ReportReadiness;
};
