# Prediction Intelligence

Phase 4 turns historical spatial intelligence into a Next Operational Day Forecast. The forecast date is based on the uploaded dataset, not the real current date:

```txt
prediction_date = max(dataset created_date) + 1 day
```

For the current historical dataset, features cover `2023-11-09` through `2024-04-08`, and the default forecast date is `2024-04-09`.

## Hotspot Daily Features

The feature builder creates one zero-filled row for every eligible junction or hidden grid for every dataset date. Zero rows are required so rolling averages, inactive days, sparse activity, and backtesting all account for gaps.

Feature rows use only historical data. For prediction date `D`, rolling inputs use `feature_date < D`. For backtesting validation date `V`, inputs use `feature_date < V`.

## Forecasting V1

Hybrid Explainable Forecasting v1 combines:

- recent 7/14/28-day activity
- same-weekday history
- trend-adjusted 7-day activity
- Phase 3 records per active day baseline
- sparse-activity adjustment

This is intentionally explainable and avoids complex ML dependencies.

## PICS-F

PICS-F means Future Parking-Induced Congestion Score. It is Phase 4's forecasted risk score and is separate from Phase 3 baseline risk.

Phase 3 `baseline_risk_score` is historical observed spatial risk.

Phase 4 `pics_f_score` is forecasted future parking-induced congestion risk.

PICS-F combines forecast volume percentile within the same hotspot type, baseline risk, trend, peak-window probability, vehicle obstruction, violation severity, hidden-grid visibility, and evidence confidence.

## Confidence And Explanation

Prediction confidence is based on history depth, recent activity, active days, evidence confidence, and stability. Each prediction stores a confidence breakdown, structured explanation JSON, readable explanation text, and an operational recommendation.

## Backtesting

Backtesting uses a lightweight walk-forward validation window over the latest available historical dates. Each validation date predicts using only earlier feature rows and compares predicted count against the actual observed count for that date.

Stored metrics include MAE, RMSE, median absolute error, MAPE, precision@10, precision@25, precision@50, recall@25, high-risk precision, and high-risk recall.

## Known Limitations

Phase 4 does not include weather, events, live ingestion, route optimization, officer assignment, deep learning, tree-based ML, H3 migration, clustering, authentication, or report export.

Report export is handled in Phase 6. The Evaluation Report can be opened with a prediction-run context, and it will use the latest completed global default balanced enforcement plan for that prediction run when one exists. If no plan exists, the report still shows the dataset, spatial, and prediction sections as a partial report.
