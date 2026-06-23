# API

All backend routes are under:

```txt
/api/v1
```

## Health

`GET /health`

Returns service status and version. Does not require a database.

## Overview

`GET /overview`

Returns dashboard metrics. Without processed data, values are safe placeholders. With Phase 2 summaries, it includes:

- `datasets_uploaded`
- `latest_dataset_status`
- `cleaned_records`
- `named_junction_records`
- `no_junction_records`
- `average_evidence_confidence`
- Phase 3 spatial counts when generated:
  - `junction_hotspots`
  - `hidden_bottlenecks`
  - `corridors`
  - `critical_hotspots`
  - `high_hotspots`
  - `map_configured`
- Phase 4 prediction summary when generated:
  - `predictions_ready`
  - `prediction_forecast_date`
  - `predicted_high_risk_zones`
  - `predicted_critical_zones`
  - `top_predicted_zone`
  - `average_prediction_confidence`
- Phase 5 enforcement-plan summary when generated:
  - `enforcement_plan_ready`
  - `enforcement_plan_date`
  - `enforcement_recommended_zones`
  - `enforcement_planning_units`
  - `enforcement_top_police_station`
  - `enforcement_top_time_window`
  - `enforcement_average_eps`

## Maps

`GET /maps/provider`

Returns Mappls provider status and whether a backend static key is configured.

`GET /maps/token`

Deprecated compatibility endpoint. Returns no secret values and points clients to `/maps/config`.

`GET /maps/config`

Returns browser-safe Mappls configuration status:

- provider
- configured
- SDK version
- map layer
- static key availability

`GET /maps/hotspots.geojson?limit=500`

Returns ranked junction hotspot point GeoJSON from spatial aggregate tables.

`GET /maps/hidden-bottlenecks.geojson?limit=500`

Returns hidden non-junction grid polygon GeoJSON from spatial aggregate tables.

`GET /maps/corridors.geojson?limit=500`

Returns corridor centroid GeoJSON from spatial aggregate tables.

`GET /maps/heatmap?limit=1000`

Returns aggregate risk points for heatmap-style rendering. It does not return raw violation rows.

`GET /maps/predictions.geojson?risk_levels=high,critical&limit=100`

Returns latest completed prediction-run point GeoJSON. The prediction map layer is off by default in the frontend and is fetched only when enabled.

`GET /maps/enforcement-plan.geojson?limit=100`

Returns latest completed enforcement-plan point GeoJSON. The enforcement layer is off by default in the frontend and is fetched only when enabled. Properties include item and unit metadata:

- `plan_unit_id`
- `unit_label`
- `unit_number`
- `sequence_order`
- `rank_within_unit`

Normal `/map` startup does not fetch this layer. `/map?layer=enforcement&plan_run_id=<completed_plan_id>` intentionally loads the selected plan layer.

## Evaluation Reports

`GET /reports/readiness`

Returns whether dataset, spatial, prediction, plan, and report readiness are satisfied for the selected or recommended context.

`GET /reports/context`

Returns report context options and the recommended default. The default prefers the latest completed global default balanced plan for the latest completed prediction run. Global default classification uses the same Phase 5 canonical config hash utility, not only `planning_mode=balanced`.

Plan options include:

- `is_global_default_plan`
- `is_balanced_plan`
- `is_custom_plan`
- `is_recommended_default`
- `selection_reason`

`GET /reports/evaluation`

Returns the full read-only evaluation report payload: metadata, executive summary, dataset and quality summaries, spatial summary, prediction summary, enforcement summary, planning units, top priority items, hidden bottleneck highlight, methodology, limitations, recommended actions, lineage, and readiness.

If no completed enforcement plan exists, the endpoint still returns dataset/spatial/prediction sections and leaves enforcement-specific sections empty or null.

`GET /reports/evaluation.json`

Downloads the same evaluation report as JSON with an attachment filename.

`GET /reports/enforcement-plan.csv`

Downloads selected enforcement plan items as CSV. CSV export requires a completed plan and does not include raw vehicle numbers, device IDs, user identifiers, Mappls keys, database URLs, or raw enforcement record fields.

## Datasets

`POST /datasets/upload`

Accepts `multipart/form-data` with a single `.csv` file. Requires database availability because uploaded metadata must be persisted. If DB is unavailable, no orphaned stored file is left behind.

`GET /datasets?limit=20&offset=0`

Lists uploaded datasets sorted latest first.

`GET /datasets/{dataset_id}`

Returns dataset detail metadata.

`POST /datasets/{dataset_id}/profile`

Performs light CSV profiling:

- row count
- detected columns
- optional `created_datetime` date range

`POST /datasets/{dataset_id}/process`

Runs synchronous Phase 2 processing for the selected dataset and returns the completed result:

- `dataset_id`
- `job_id`
- `status`
- `processed_rows`
- `cleaned_rows`
- `invalid_rows`
- `message`

The endpoint deletes prior Phase 2 outputs for that dataset before reprocessing, updates `processing_jobs`, and commits per chunk.

`POST /datasets/{dataset_id}/generate-spatial-intelligence`

Runs synchronous Phase 3 spatial aggregation for a Phase 2 processed dataset. The endpoint deletes prior Phase 3 outputs for that dataset, then regenerates:

- junction hotspots
- hidden bottlenecks
- corridor intelligence
- baseline risk levels and score breakdowns
- PostGIS centroid and grid geometries

The response returns generated aggregate counts and high/critical hotspot counts.

`POST /datasets/{dataset_id}/generate-predictions`

Runs synchronous Phase 4 prediction generation. Defaults to the next operational day, calculated from the dataset max `created_date + 1 day`. Request body:

- `prediction_date` optional
- `horizon_days` default `1`
- `force` default `true`
- `run_backtest` default `true`

The endpoint is idempotent for the same dataset, prediction date, model name, and model version.

`POST /datasets/{dataset_id}/generate-enforcement-plan`

Runs synchronous Phase 5 enforcement-plan generation from a completed Phase 4 prediction run. Defaults:

- `planning_mode`: `balanced`
- `risk_levels`: `["high", "critical"]`
- `max_items`: `50`
- `planning_units`: `6`
- `max_items_per_unit`: `8`
- `include_hidden_bottlenecks`: `true`
- `hidden_min_share`: `0.30`
- `force`: `true`

The plan date is always the prediction run date. Selection uses `effective_max_items = min(max_items, planning_units * max_items_per_unit)`. Same-config idempotency uses a stable `config_hash`; `force=false` reuses a completed matching plan, while `force=true` replaces only matching-config outputs.

## Enforcement Planner

`GET /enforcement-plans?limit=20&offset=0`

Lists enforcement plan runs. Default limit is `20`, max is `100`. Optional filters include `dataset_id`, `prediction_run_id`, and `status`.

`GET /enforcement-plans/{plan_run_id}`

Returns plan-run detail with units and top items.

`GET /enforcement-plans/{plan_run_id}/items?limit=50&offset=0`

Lists plan items. Default limit is `50`, max is `500`. Optional filters include `priority_level`, `hotspot_type`, `police_station`, `time_window`, and `unit_id`.

`GET /enforcement-plans/{plan_run_id}/units`

Returns planning units in sequence order.

`GET /enforcement-plans/{plan_run_id}/summary`

Returns priority, station, time-window, and hotspot-type summaries.

## Prediction Intelligence

`GET /prediction-runs?limit=20&offset=0`

Lists prediction runs. Default limit is `20`, max is `100`.

`GET /prediction-runs/{run_id}`

Returns prediction run detail.

`GET /predictions/summary`

Returns latest completed run summary unless `run_id` or `dataset_id` is provided.

`GET /predictions?limit=50&offset=0`

Lists predictions from the latest completed run by default. Default limit is `50`, max is `500`. Optional filters include `dataset_id`, `run_id`, `hotspot_type`, `risk_level`, `risk_levels`, `confidence_label`, and `police_station`.

`GET /predictions/{prediction_id}`

Returns prediction detail, including PICS-F breakdown, confidence breakdown, explanation, peak windows, and recommendation.

## Spatial Intelligence

`GET /hotspots?limit=50&offset=0`

Lists ranked named-junction hotspots. Optional filters:

- `dataset_id`
- `risk_level`
- `police_station`

`GET /hotspots/{hotspot_id}`

Returns junction hotspot detail and score breakdown.

`GET /hidden-bottlenecks?limit=50&offset=0`

Lists ranked non-junction grid bottlenecks. Optional filters:

- `dataset_id`
- `risk_level`
- `police_station`

`GET /hidden-bottlenecks/{hotspot_id}`

Returns hidden bottleneck detail and score breakdown.

`GET /corridors?limit=50&offset=0`

Lists extracted corridor intelligence. Optional filters:

- `dataset_id`
- `risk_level`

`GET /corridors/{corridor_id}`

Returns corridor detail and score breakdown.

## Processing Jobs

`GET /processing-jobs/{job_id}`

Returns job status, progress, timestamps, message, and error message if failed.

## Dataset Summaries

`GET /datasets/{dataset_id}/processing-summary`

Returns the persisted Phase 2 summary with row counts, coordinate counts, date ranges, validation counts, SCITA counts, duplicate counts, average scores, and summary JSON.

`GET /datasets/{dataset_id}/validation-summary`

Returns validation status counts and average evidence confidence.

`GET /datasets/{dataset_id}/vehicle-summary`

Returns raw and effective vehicle counts, correction counts/rates, and obstruction score aggregates.

`GET /datasets/{dataset_id}/violation-summary`

Returns exploded normalized violation counts, severity distribution, and multi-violation counts.

`GET /datasets/{dataset_id}/time-summary`

Returns hourly, time-window, day-of-week, and monthly counts.

## Quality Issues

`GET /datasets/{dataset_id}/quality-issues?limit=50&offset=0`

Optional filters:

- `issue_type`
- `issue_severity`

Returns paginated quality issue rows plus issue and severity summaries.
