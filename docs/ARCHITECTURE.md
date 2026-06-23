# Architecture

## System Shape

```txt
Browser / Next.js App Router
  -> central API client in apps/web/lib/api.ts
    -> FastAPI /api/v1
      -> service layer
        -> SQLAlchemy session layer
          -> PostgreSQL + PostGIS
```

The frontend is a light gov-tech dashboard with a sidebar shell, high-level dashboard, live Mappls-ready map surface, Hotspots, Hidden Bottlenecks, Data Quality command center, Prediction Intelligence page, Enforcement Planner page, and Evaluation Report page.

The backend keeps route handlers thin. Dataset upload/profile, synchronous processing, normalization, feature engineering, summary aggregation, spatial aggregation, map layer serialization, and quality issue listing live behind service modules.

## Backend Modules

- `app/api/routes`: FastAPI route definitions.
- `app/services/dataset_service.py`: upload, list, detail, profile, and process entrypoint.
- `app/services/processing_service.py`: Phase 2 synchronous chunk processor.
- `app/services/cleaning_service.py`: raw CSV row to cleaned/exploded/issue records.
- `app/services/summary_service.py`: aggregate summaries and API response data.
- `app/services/data_quality_service.py`: quality issue pagination and filtering.
- `app/services/spatial_intelligence_service.py`: Phase 3 spatial generation orchestration.
- `app/services/hotspot_service.py`: junction and hidden grid hotspot aggregation/listing.
- `app/services/corridor_service.py`: corridor extraction, aggregation, and listing.
- `app/services/map_layer_service.py`: GeoJSON and heatmap aggregate responses.
- `app/services/prediction_service.py`: Phase 4 prediction orchestration.
- `app/services/prediction_feature_service.py`: zero-filled hotspot daily feature building.
- `app/services/pics_f_service.py`: forecasted PICS-F scoring.
- `app/services/enforcement_planner_service.py`: Phase 5 enforcement-plan orchestration.
- `app/services/enforcement_priority_service.py`: enforcement priority score and recommendation logic.
- `app/services/enforcement_selection_service.py`: candidate filtering, hidden coverage, and effective-capacity selection.
- `app/services/enforcement_assignment_service.py`: planning-unit assignment and sequencing.
- `app/services/report_context_service.py`: Phase 6 report readiness and default context resolution.
- `app/services/evaluation_report_service.py`: read-only evaluation report aggregation.
- `app/services/report_export_service.py`: JSON/CSV export helpers.
- `app/utils`: normalization, time, geo, scoring, violation parsing, and hashing helpers.

## Database

PostgreSQL/PostGIS is the target database. App startup remains graceful when DB is unavailable.

Phase 1 tables:

- `datasets`
- `processing_jobs`

Phase 2 tables:

- `violation_records_cleaned`
- `violation_types_exploded`
- `dataset_processing_summaries`
- `data_quality_issues`

Phase 3 tables:

- `spatial_hotspots`
- `corridor_intelligence`

Phase 4 tables:

- `prediction_runs`
- `hotspot_daily_features`
- `hotspot_predictions`
- `prediction_backtests`

Phase 5 tables:

- `enforcement_plan_runs`
- `enforcement_plan_units`
- `enforcement_plan_items`

`violation_records_cleaned` and `violation_types_exploded` have `geometry(Point, 4326)` columns created through raw SQL in Alembic. SQLAlchemy does not use GeoAlchemy2; geometry values are populated after inserts with `ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)`.

`spatial_hotspots` and `corridor_intelligence` also use raw SQL/PostGIS geometry columns and GIST indexes. Hidden bottlenecks store 0.001-degree grid polygons; hotspots and corridors store centroid points.

## Processing Flow

```txt
CSV file
-> pandas chunk reader, chunksize 25000
-> column normalization
-> row cleaning and feature derivation
-> bulk insert cleaned records, exploded violations, quality issues
-> commit per chunk
-> populate PostGIS geometry
-> duplicate detection by stable record_hash
-> processing summary aggregation
-> dataset/job status update
```

Rows with bad timestamps, coordinates, vehicles, or violations are still inserted with flags and quality issues. Only unreadable/uninsertable rows count as `invalid_rows`.

## Spatial Flow

```txt
Phase 2 cleaned records
-> explicit generate-spatial-intelligence request
-> delete prior Phase 3 outputs for that dataset
-> SQL aggregate named junction hotspots
-> SQL aggregate hidden non-junction grid bottlenecks
-> SQL aggregate corridor intelligence
-> baseline risk scoring
-> PostGIS centroid/grid geometry population
-> GeoJSON and heatmap APIs read from aggregate tables
```

Generation is synchronous for Phase 3 and operates on aggregate groups rather than Python row-by-row iteration over raw cleaned records.

## Frontend Data Flow

`/data-quality` loads all datasets, defaults to the latest profiled or processed dataset, and lets the user switch datasets. It calls summary endpoints for charts and quality issue tables.

`/dashboard` stays high-level: latest dataset status, cleaned records, junction hotspots, hidden bottlenecks, critical/high risk zones, Mappls status, and navigation to Map and Data Quality.

`/predictions` is the Phase 4 command page for generating and reviewing the Next Operational Day Forecast. It shows PICS-F, peak windows, confidence, explanations, recommendations, and backtest metrics.

## Prediction Flow

```txt
Phase 2 cleaned records + Phase 3 hotspots
-> readiness checks
-> zero-filled hotspot daily features
-> no-leakage rolling features
-> Hybrid Explainable Forecasting v1
-> PICS-F forecasted risk scoring
-> confidence, explanation, recommendation
-> lightweight backtesting
-> prediction APIs and lazy map layer
```

Phase 3 `baseline_risk_score` is historical observed spatial risk. Phase 4 `pics_f_score` is forecasted future parking-induced congestion risk.

## Enforcement Planner Flow

```txt
Latest completed Phase 4 prediction run
-> stable canonical planner config and config_hash
-> high/critical prediction candidate filtering
-> EPS enforcement priority scoring
-> effective capacity and hidden-grid coverage selection
-> planning unit assignment
-> unit/item summaries and lazy map GeoJSON layer
```

Phase 5 `eps_score` is an operational enforcement-priority score derived from PICS-F, forecast pressure, confidence, baseline risk, hidden visibility, evidence/actionability, and the selected planning mode. It is decision support only; it does not dispatch officers or calculate Mappls routes.

## Evaluation Report Flow

```txt
Existing Phase 2-5 summary tables
-> report context resolution
-> global default balanced plan classification by Phase 5 config_hash
-> dynamic evaluation report payload
-> browser print, JSON export, and enforcement CSV export
```

The report defaults to the latest completed global default balanced plan for the selected prediction run. A station-filtered balanced plan is treated as a custom plan because its config hash differs from the default config. Phase 6 does not add report tables or mutate database rows.

## Mappls

MapmyIndia / Mappls is the only visible map provider. Phase 3 uses a static key passed to Mappls Web JS as `access_token`. The backend exposes safe configuration status through `/maps/config`; the frontend needs `NEXT_PUBLIC_MAPPLS_STATIC_KEY` for live SDK loading and renders a missing-key state by default.
