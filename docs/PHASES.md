# Phases

## Phase 1: Foundation

Completed:

- Next.js dashboard shell
- FastAPI backend shell
- PostgreSQL/PostGIS-ready schema
- Alembic migration setup
- DB-unavailable-safe startup
- Mappls token readiness and placeholder map
- CSV upload/profile workflow
- Initial docs and tests

## Phase 2: Data Intelligence Foundation

Completed:

- Cleaned enforcement record model.
- Exploded violation model.
- Dataset processing summary model.
- Data quality issue model.
- Raw SQL PostGIS geometry population.
- Chunked synchronous processing with per-chunk commits.
- Vehicle, violation, validation, SCITA, time, coordinate, and evidence normalization.
- Stable record hashing and duplicate marking.
- Summary APIs for processing, validation, vehicle, violation, time, and issues.
- Data Quality command center with dataset switching, process/reprocess controls, charts, and issue table.
- Dashboard high-level Phase 2 metrics.

## Phase 3: Spatial Intelligence And Map Activation

Completed:

- Junction hotspot aggregate table and ranking API.
- Hidden non-junction 0.001-degree grid bottleneck aggregate table and ranking API.
- Corridor intelligence aggregate table and API.
- Baseline risk scoring with high and critical risk levels.
- GeoJSON and heatmap aggregate APIs for Mappls overlays.
- Static-key Mappls Web JS readiness with graceful missing-key state.
- Data Quality spatial generation controls.
- Map, Hotspots, Hidden Bottlenecks, and Dashboard Phase 3 UI surfaces.

## Phase 4: Prediction Intelligence And PICS-F Forecasting

Completed:

- Next Operational Day Forecast
- zero-filled hotspot daily features
- Hybrid Explainable Forecasting v1
- PICS-F forecasted parking-induced congestion score
- peak-window risk prediction
- prediction confidence, explanation, and recommendation
- lightweight backtesting
- prediction APIs, page, dashboard cards, and lazy map layer

## Phase 5: Enforcement Planner

Completed:

- Enforcement Priority Plan generation from completed Phase 4 prediction runs
- stable same-config `config_hash` idempotency
- effective-capacity selection using `max_items`, `planning_units`, and `max_items_per_unit`
- balanced high/critical candidate selection with hidden-grid coverage targets
- EPS enforcement priority scoring and priority labels
- planning unit assignment, sequencing, recommendation text, and GeoJSON map layer
- `/planner` command page and `/patrol-planner` compatibility redirect

## Phase 6: Evaluation Report And Demo Readiness

Completed:

- read-only `/reports` evaluation report
- default context selection for the global default balanced Phase 5 plan
- browser Print / Save PDF workflow
- JSON report export
- enforcement plan CSV export
- report-to-map link for explicitly selected enforcement plans
- evaluator demo readiness documentation
