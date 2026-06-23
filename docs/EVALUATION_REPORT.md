# Evaluation Report

Phase 6 adds an evaluator-facing report and export workflow at `/reports`.

## What It Does

The Evaluation Report combines the completed pipeline into one decision-support summary:

- Phase 2 data processing and quality transparency
- Phase 3 spatial intelligence and hidden bottleneck discovery
- Phase 4 PICS-F next-operational-day prediction intelligence
- Phase 5 EPS enforcement priority planning

Reports are generated dynamically from existing tables. Phase 6 does not add report history tables and does not require a database migration.

## Default Report Context

The report defaults to the latest completed global default balanced enforcement plan for the latest completed prediction run.

Global default balanced means the Phase 5 default config:

```txt
planning_mode = balanced
risk_levels = high,critical
max_items = 50
planning_units = 6
max_items_per_unit = 8
include_hidden_bottlenecks = true
hidden_min_share = 0.30
min_confidence_score = 0
police_station = null
time_windows = []
allow_moderate_fallback = false
```

The report uses the same Phase 5 canonical config hash utility to classify the default plan. This prevents station-filtered or otherwise custom balanced plans from becoming the default evaluator report.

For the current local dataset, the default plan is:

```txt
plan_run_id = f7aeaf55-4e27-4bde-8aef-fb047902150b
config_hash = 4626f85c9770bcad391e633fc070b7107851fe2c2fd16bd7b4fe8f001f6111b7
```

## Exports

- `GET /api/v1/reports/evaluation.json` downloads the full report payload.
- `GET /api/v1/reports/enforcement-plan.csv` downloads selected enforcement plan items.
- Browser print is used for PDF through the `Print / Save PDF` button.

CSV export includes only selected plan item fields and approved IDs. It does not expose raw vehicle numbers, device IDs, user identifiers, Mappls keys, or database URLs.

## Map Integration

Normal `/map` startup remains lightweight and does not fetch the enforcement layer.

The report can intentionally open:

```txt
/map?layer=enforcement&plan_run_id=<completed_plan_id>
```

Only this explicit URL auto-loads the selected enforcement plan layer.

## Demo Flow

1. Open Dashboard for readiness.
2. Open Map to show lightweight lazy layers.
3. Open Predictions to explain PICS-F.
4. Open Enforcement Planner to explain EPS and planning units.
5. Open Evaluation Report to show the exportable decision-support summary.

Phase 6 does not implement officer dispatch, live tracking, Mappls routing, server-side PDF generation, authentication, weather/events, or a new prediction model.
