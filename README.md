# CurbFlow AI

Predict. Prioritize. Decongest.

CurbFlow AI is a parking-induced congestion intelligence platform. The current implementation includes the Phase 1 product foundation, Phase 2 data intelligence foundation, Phase 3 spatial intelligence, Phase 4 prediction intelligence, Phase 5 enforcement planning, and Phase 6 evaluation reporting: uploaded CSV rows can be cleaned, mapped into spatial hotspots, forecast for the next operational day, scored with PICS-F, converted into station/time-window enforcement priority plans, and exported as an evaluator-facing report.

## Repository Structure

```txt
apps/
  api/  FastAPI backend, SQLAlchemy models, Alembic migrations, tests
  web/  Next.js dashboard, Mappls-ready map page, Data Quality command center
docs/   Architecture, API, pipeline, Mappls, and phase notes
```

## Current Scope

Implemented:

- CSV upload and light profiling.
- Synchronous Phase 2 processing for uploaded datasets.
- Cleaned enforcement records, exploded violation records, processing summaries, and quality issues.
- PostGIS point geometry creation for valid coordinates.
- Dashboard overview and Data Quality charts/tables.
- Mappls-only live map overlays for observed and predicted risk.
- Next Operational Day Forecast generation.
- PICS-F forecasted parking-induced congestion scoring.
- Enforcement Priority Plan generation from completed PICS-F predictions.
- Evaluation Report page with browser print, JSON export, and enforcement plan CSV export.

Not implemented yet:

- Dispatch tracking, Mappls routing, auth, H3/network segmentation, weather/event enrichment, server-side PDF generation, or complex ML models.

## Backend Setup

PowerShell:

```powershell
cd apps/api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

API docs:

```txt
http://localhost:8000/docs
```

Tests:

```powershell
cd apps/api
pytest
```

The API still starts when PostgreSQL/PostGIS is unavailable. Health, overview, and Mappls readiness routes return safe placeholder data; dataset persistence and processing routes return clear database-unavailable errors.

## Frontend Setup

```powershell
cd apps/web
npm install
npm run dev
```

Frontend:

```txt
http://localhost:3000
```

Useful pages:

- `http://localhost:3000/dashboard`
- `http://localhost:3000/map`
- `http://localhost:3000/data-quality`
- `http://localhost:3000/predictions`
- `http://localhost:3000/planner`
- `http://localhost:3000/reports`

## Database

The DB service is intentionally DB-only:

```powershell
docker compose up -d db
```

By default Docker maps Postgres to local port `5432`. If that port is already occupied, set:

```env
POSTGRES_PORT=5433
DATABASE_URL=postgresql://curbflow:curbflow_password@127.0.0.1:5433/curbflow_db
```

Then run:

```powershell
cd apps/api
alembic upgrade head
```

Migrations create:

- PostGIS extension
- `datasets`
- `processing_jobs`
- `violation_records_cleaned`
- `violation_types_exploded`
- `dataset_processing_summaries`
- `data_quality_issues`
- `spatial_hotspots`
- `corridor_intelligence`
- `prediction_runs`
- `hotspot_daily_features`
- `hotspot_predictions`
- `prediction_backtests`
- `enforcement_plan_runs`
- `enforcement_plan_units`
- `enforcement_plan_items`

## Environment Files

Copy examples before local customization:

```powershell
Copy-Item .env.example .env
Copy-Item apps/api/.env.example apps/api/.env
Copy-Item apps/web/.env.example apps/web/.env.local
```

Mappls uses the Phase 3 static-key model. Keep the browser key in `apps/web/.env.local` as `NEXT_PUBLIC_MAPPLS_STATIC_KEY`; backend `/api/v1/maps/config` exposes only safe configuration status.

## Phase 2 Workflow

1. Start PostGIS and run migrations.
2. Start the backend on port `8000`.
3. Start the frontend on port `3000`.
4. Open `/data-quality`.
5. Upload a CSV.
6. Profile the dataset.
7. Process or reprocess the selected dataset.
8. Review processing summary cards, charts, and quality issues.

The processing, spatial generation, prediction generation, and enforcement-plan generation endpoints are synchronous in the local build. Prediction and enforcement dates use historical dataset dates; they do not use the real current date for the forecast or plan. Phase 6 reports are read-only and generated dynamically from existing tables.
