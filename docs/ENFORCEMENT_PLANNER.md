# Enforcement Planner

Phase 5 converts completed Phase 4 PICS-F predictions into an Enforcement Priority Plan.

## Inputs

- latest completed prediction run, or an explicit `prediction_run_id`
- high/critical predictions by default
- optional planner filters such as planning mode, police station, confidence floor, and hidden-grid inclusion

The plan date is always `prediction_run.prediction_date`. For the current historical dataset this is `2024-04-09`.

## Idempotency

Each plan run stores a stable `config_hash` generated from canonical JSON. Arrays are sorted before hashing, so equivalent risk-level or time-window orderings reuse the same hash.

The hash includes:

- `prediction_run_id`
- `planning_mode`
- `risk_levels`
- `max_items`
- `planning_units`
- `max_items_per_unit`
- `include_hidden_bottlenecks`
- `hidden_min_share`
- `min_confidence_score`
- `police_station`
- `time_windows`
- `allow_moderate_fallback`

It excludes `force`, timestamps, and random values.

`force=false` reuses an existing completed plan with the same config. `force=true` replaces only matching-config outputs.

## Global Default Balanced Plan

Phase 6 reports use the same canonical config hash to identify the global default balanced plan. The report default is not chosen by `planning_mode=balanced` alone because station-filtered or otherwise custom plans can also use balanced mode.

The global default uses:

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

Any plan with a different config hash is treated as a custom plan for the Evaluation Report selector.

## Selection

The planner uses:

```txt
effective_max_items = min(max_items, planning_units * max_items_per_unit)
```

Default capacity is `min(50, 6 * 8) = 48`.

Balanced mode targets hidden bottleneck coverage using the effective capacity. With the default `hidden_min_share=0.30`, the target is `ceil(48 * 0.30) = 15`, when enough hidden candidates exist.

If high/critical candidates are fewer than capacity, the planner returns the available candidates and reports the selected count. Moderate predictions are not added unless moderate fallback is explicitly enabled.

## EPS

`eps_score` is the Phase 5 Enforcement Priority Score. It combines PICS-F, predicted pressure percentile within hotspot type, confidence, peak-window strength, hidden visibility, baseline risk, evidence/actionability, and mode weights.

Priority levels:

- `monitor`: `0-40`
- `priority_watch`: `41-65`
- `high_priority`: `66-80`
- `urgent_priority`: `81-100`

Urgent priority is not forced.

## Map Layer

`/maps/enforcement-plan.geojson` returns latest completed plan items by default. The frontend map keeps this layer off by default and fetches it only when the user enables Enforcement Plan.

GeoJSON properties include:

- item priority, EPS, action, reason, and recommendation
- prediction context such as PICS-F, confidence, and predicted count
- unit metadata: `plan_unit_id`, `unit_label`, `unit_number`, `sequence_order`, and `rank_within_unit`

Phase 5 does not dispatch officers, track live patrols, call Mappls routing/Directions, or generate reports. Phase 6 adds the read-only Evaluation Report and export workflow.
