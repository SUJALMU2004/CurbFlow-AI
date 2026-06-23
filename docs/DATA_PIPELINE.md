# Data Pipeline

## Implemented Phase 2 Flow

```txt
Raw CSV
-> light profiling
-> column normalization
-> synchronous chunked processing
-> cleaned enforcement records
-> exploded violation records
-> quality issue rows
-> PostGIS geometry
-> duplicate detection
-> dataset processing summary
```

Processing is synchronous in Phase 2. The API request waits for completion, while `processing_jobs` is updated with status, progress, and message.

## Chunking And Persistence

- CSV read chunksize: `25000`.
- Prior Phase 2 outputs are deleted before reprocessing a dataset.
- Inserts are bulk operations per chunk.
- Commits happen per chunk, not per row.
- Geometry is populated after chunk inserts with raw SQL:
  - `ST_SetSRID(ST_MakePoint(longitude, latitude), 4326)`
- Duplicate detection runs after all chunks.

## Cleaned Records

Each readable source row becomes one `violation_records_cleaned` row.

Source row number is the 1-based data row index, excluding the header. CSV `id` is stored as `raw_reference_id`.

Rows with bad timestamp, coordinate, vehicle, violation, validation, or station values are still inserted and flagged. `invalid_rows` only means unreadable or uninsertable rows.

## Feature Rules

Time:

- `created_datetime` is parsed as UTC when timezone is missing.
- IST features are derived for date, hour, day, month, weekend, and time window.

Validation confidence:

- blank/null: `unvalidated`, `0.50`
- approved: `1.00`
- processing: `0.65`
- created1: `0.60`
- duplicate: `0.25`
- rejected: `0.00`
- unknown: `0.40`

Vehicle normalization:

- `MOPED -> scooter`
- bus variants including `PRIVATE BUS`, `BUS (BMTC/KSRTC)`, `TOURIST BUS`, `SCHOOL VEHICLE`, `FACTORY BUS -> bus`
- `VAN -> van`, obstruction score `2.5`
- `TEMPO -> lgv`
- `JEEP -> car`
- `LORRY/GOODS VEHICLE`, `MINI LORRY -> lorry`
- `TANKER`, `TRACTOR -> hgv`
- `OTHERS` or unmapped values -> `unknown`, obstruction score `1.5`, low-severity issue

Violation normalization focuses on parking-induced congestion:

- `PARKING NEAR BUSTOP/SCHOOL/HOSPITAL ETC -> parking_near_sensitive_zone`
- `PARKING NEAR TRAFFIC LIGHT OR ZEBRA CROSS -> parking_near_signal_zebra`
- `PARKING OPPOSITE TO ANOTHER PARKED VEHICLE -> double_parking`
- `PARKING OTHER THAN BUS STOP -> no_parking`
- Non-parking or unclear values -> `other`, raw value preserved, low-severity `unknown_violation_type`

## Quality Issues

One `data_quality_issues` row is stored per meaningful affected record for:

- missing or invalid timestamp
- missing, invalid, or outside-soft-bounds coordinate
- missing or unknown vehicle
- missing or unknown violation
- missing station
- rejected status
- duplicate status
- possible duplicate
- missing location text

`no_junction` is stored as a flag and summary count only, not as per-record issue rows.

## Duplicate Detection

`record_hash` is stable across case and whitespace differences. After all chunks are inserted, every row sharing a duplicated hash gets the `possible_duplicate` flag and a quality issue row. Duplicate count means all rows involved in duplicated hashes.

## Implemented Phase 3 Flow

```txt
Cleaned records
-> junction aggregation
-> hidden non-junction grid aggregation
-> corridor extraction and aggregation
-> baseline risk scoring
-> spatial aggregate tables
-> GeoJSON and heatmap APIs
-> Mappls overlays
```

Phase 3 generation is explicit and synchronous:

```txt
POST /api/v1/datasets/{dataset_id}/generate-spatial-intelligence
```

Prior Phase 3 outputs for the selected dataset are deleted before regeneration.

## Spatial Rules

Junction hotspots:

- `is_named_junction = true`
- grouped by police station and junction name
- threshold: `total_records >= 20`

Hidden bottlenecks:

- `is_named_junction = false`
- valid soft-bound coordinates
- 0.001-degree grid
- threshold: `total_records >= 15` and `active_days >= 3`

Corridors:

- extracted from `normalized_location_text`
- excludes `unknown_corridor`
- threshold: `total_records >= 50`

Baseline risk score:

- volume percentile
- persistence
- violation severity
- vehicle obstruction
- morning peak share
- multi-violation share
- repeat vehicle share
- evidence confidence
- hidden-grid bonus of 5 points

Risk levels:

- `low`: `0-30`
- `moderate`: `31-55`
- `high`: `56-75`
- `critical`: `76-100`

## Implemented Phase 4 Flow

```txt
Spatial hotspots
-> zero-filled daily hotspot features
-> rolling temporal features without target-date leakage
-> next operational day forecast
-> PICS-F score
-> peak-window prediction
-> confidence, explanation, recommendation
-> lightweight backtest metrics
```

PICS-F belongs to Phase 4. Phase 3 `baseline_risk_score` is historical observed spatial risk; Phase 4 `pics_f_score` is forecasted future parking-induced congestion risk.

Prediction date defaults to dataset max `created_date + 1 day`. For the current historical dataset, the feature range is `2023-11-09` to `2024-04-08`, and the default forecast date is `2024-04-09`.

## Implemented Phase 5 Flow

```txt
Completed PICS-F prediction run
-> high/critical candidate filtering
-> EPS enforcement priority scoring
-> effective-capacity and hidden-grid coverage selection
-> planning unit assignment
-> enforcement plan items, units, summaries, and map GeoJSON
```

The plan date is the prediction run date, not the real current date. For the current dataset, the default plan date is `2024-04-09`.

## Later Pipeline Stages

Not implemented in Phase 5:

- H3 or network segmentation
- live dispatch or officer tracking
- Mappls routing/Directions
- report generation
