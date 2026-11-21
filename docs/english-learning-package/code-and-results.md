# Code walkthrough and interpretation of results

This guide explains the existing implementation and recorded experiment results.

## 1. From CSV to final prediction

`experiment.py → results/selection.json → package.py → training_config.json → train.py → artifacts/models.pkl → Forecaster.predict`

Training and inference share the feature function. Both final models use histogram gradient boosting. The regressor predicts demand residuals and the classifier predicts price-class probabilities.

### 79 input features

| Feature group | Count | Construction |
|---|---:|---|
| Daily sine and cosine terms | 6 | Harmonics k=1, 2, 3 with 48 slots per cycle |
| Annual sine and cosine terms | 4 | Harmonics k=1, 2 with a 365.25-day period |
| One-hot weekdays | 7 | Monday through Sunday |
| Raw weather for three cities | 12 | Temperature, relative humidity, cloud cover and solar radiation |
| Market lags | 24 | Lags of 1, 2, 7 and 14 days at the same slot for six market columns |
| Seven-day same-slot means | 6 | Same half-hour averaged over the previous seven days for each market column |
| Previous-day means | 6 | Mean over the preceding market day for each market column |
| Historical price margins | 3 | NSW same-slot prices at lags 1, 2 and 7 minus the previous day's mean price, then arcsinh |
| Nonlinear temperature and changes | 9 | Per city, max(T−22,0)², max(16−T,0)² and same-slot temperature change from yesterday |
| Weekend and daily cycle interactions | 2 | Weekend indicator times the first daily sine and cosine |
| Total | 79 | All market features use completed days |

Price lags and means use `arcsinh(z/100)`, which accommodates negative prices and compresses extremes. True prices keep their original scale. Calendar features use the timestamp minus 30 minutes so midnight belongs to the correct market day.

### Residual regression

The anchor is the equal mean of yesterday's and last week's same-slot demand. Train on observed demand minus the anchor. Add the predicted residual back to obtain the MW forecast and clip to [0, 20,000] for the interface. The anchor stays fixed in ablation and permutation experiments, so residual-model removal of demand features still leaves the anchor's demand history in the forecast.

### The two thresholds

The previous day's observed mean price changes daily and defines the true price label and the price margin features. The model's probability threshold is 0.5 and converts class-1 probabilities to predictions. The `threshold` in `training_config.json` is the probability cutoff.

### Configuration and artifacts

Both selected families are `tree`. The best Ridge alpha is 1000 and logistic C is 1. Both trees use `max_leaf_nodes=31`, 120 iterations, learning rate .08, L2 regularisation 10 and `early_stopping=False`. The seed is 9417 and both final strategies are `periodic_expanding`.

`cluster_k=2`, `pca_components=5` and `pca_variance≈0.962424` describe retrospective day-type analysis. `input_threshold≈1.339701` and `error_threshold≈3.368072` are historical detector thresholds. Live-week inference uses frozen parameters.

The manifest records Python 3.11.13, NumPy 2.4.6, pandas 3.1.0 and scikit-learn 1.9.1. Both tasks fit on 294,432 rows from 2010-01-15 through 2026-10-31. The first two weeks lack the 14-day lag. `models.pkl` is the fitted binary artifact.

## 2. Source files

| File | What to trace |
|---|---|
| `my_package/model.py` | Market-day mapping, calendar and weather, lags, prior-day statistics, 79 float32 features, residual and probability prediction |
| `my_package/train.py` | Integrity checks, labels, valid rows, final strategy window, fitting, pickle and manifest |
| `analysis/experiment.py` | 2014 tuning, frozen refitting, day-end information, detectors, update budget and timing, monthly intervals, day types and importance |
| `analysis/supplement.py` | Refit after each feature group removal, probability sensitivity, annual distributions and both validation baselines |
| `analysis/validation_detail.py` | Four validation metrics and December weekly analogues, with 2025 marked reserved and other complete December weeks marked development |
| `analysis/tables.py` | Alarm episodes, weighted summaries, overall balanced accuracy and interval widths |
| `analysis/plots.py` | All figure values computed from results |
| `analysis/package.py` | Copy configuration, train final models and rebuild the ZIP |
| `analysis/audit.py` | Check offline and online feature parity and isolation from future data on three representative days, including leap day, plus interface and budget checks |
| `harness/dayahead.py` | Authoritative market day, scoring and baseline label threshold |
| `harness/run_day.py` | Time a single-day subprocess, capture exceptions and validate output |
| `harness/sandbox.py` | Docker limits, safe extraction, JSON validation and package structure and size checks |
| `check_submission.py` | Run days separately, compare successful days with baselines and report failures |
| `example_package/*.py` | Seven-day same-slot average and configuration reading and writing |
| `template/model.py` | Required interface for a Forecaster implementation |

The experiment predicts in segments. Each segment's model fits only data before its start and each row's features use market history available for that day. With parameters fixed within a segment, batch and daily prediction are equivalent. An alarm based on today's outcomes can affect tomorrow's forecast.

## 3. Read the results

Lower MAPE and MAE and higher accuracy and balanced accuracy are better. Use percentage points for absolute differences between percentage metrics.

| Period or model | MAPE (%) | MAE (MW) | Accuracy (%) | Balanced accuracy (%) |
|---|---:|---:|---:|---:|
| 2014 same slot yesterday | 4.9350 | 394.4224 | 73.9041 | 73.9862 |
| 2014 same slot last week | 4.9339 | 401.2561 | 74.2466 | 74.2818 |
| 2015–2026 frozen linear | 5.1110 | 381.5100 | 72.0741 | 69.7470 |
| 2015–2026 frozen tree | 4.0589 | 302.8212 | 75.7385 | 73.7653 |
| 2015–2026 same slot yesterday | 6.1501 | 470.6383 | 73.8104 | 73.4206 |
| 2015–2026 same slot last week | 7.4217 | 569.7349 | 70.8068 | 70.4167 |
| 2015–2026 periodic expanding | 3.4104 | 255.6414 | 78.5863 | 77.6776 |
| 2015–2026 periodic sliding | 3.4318 | 258.0953 | 77.8257 | 76.8642 |
| 2015–2026 triggered sliding | 3.4086 | 256.6293 | 78.4889 | 77.5081 |
| Final strategy, development 2015–2024 | 3.2163 | 246.4251 | 78.0945 | 76.9235 |
| Final strategy, reserved 2025–2026 | 4.4703 | 305.9659 | 81.2718 | 81.2058 |

On 2014 validation, the best linear and tree demand MAPEs were 2.9644% and 2.4308%. The best linear and tree classification balanced accuracies were 78.7820% and 81.6052%. The tree advantage is established for that validation year.

Triggered sliding had slightly lower full-history MAPE than periodic expanding. Final selection used the development period, where periodic expanding was selected. All three adaptation strategies used six retrains for each task. Compare error, timing and later-period stability at that common budget.

### Ablation

| Removed group | Demand MAPE (%) | Price balanced accuracy (%) |
|---|---:|---:|
| None (79 features) | 2.4308 | 81.6052 |
| Weather (58 remaining) | 2.8710 | 80.9501 |
| Neighbouring regions (55 remaining) | 2.4727 | 81.4504 |
| Calendar (60 remaining) | 3.3209 | 81.1684 |

Demand was more sensitive to calendar and weather in this validation design. Neighbouring regions offered a smaller gain. Correlated features and the small search grid limit interpretation, and ablation measures predictive performance rather than a causal effect.

### Intervals

For periodic expanding, median monthly MAPE interval widths were about 0.3429 percentage points with independent half-hours and 1.1430 with whole-day sampling. The median of monthly width ratios was about 3.2118. For accuracy the corresponding widths were 4.1908 and 8.5358, with a median ratio of 2.0401. Ratios are calculated month by month before taking the median.

Wider bootstrap intervals are consistent with within-day correlation. Daily blocks still leave heatwaves and other cross-day dependence unmodelled. Validating 95% coverage would require separate evidence. The implementation clips both independent interval bounds to [0,100], which matches the accuracy scale. MAPE can exceed 100%.

### Historical week analogues

Across the 96 complete weeks in the recent reserved period, demand MAPE had a median of 4.1714% and empirical 2.5th–97.5th percentiles of 2.3346–8.1393%. Price balanced accuracy had a median of 80.6759% and empirical endpoints of 66.3961–93.0025%. These summarise historical performance. Use the [December breakdown](../../results/december_week_analogues.csv), seasonality and model age to justify the team's separate live-week forecast.

## 4. Figure index

| Figure | What it shows |
|---|---|
| 01_frozen_monthly | Monthly demand MAPE and price accuracy for frozen models and both baselines. Shading shows day-block intervals. |
| 02_adaptation_monthly | Frozen models and the three updating strategies, with balanced accuracy for price. |
| 03_interval_widths | Widths for independent half-hour and day-block intervals. |
| 04_daytypes | Normalised representative curves and annual day-type shares. |
| 05_drift_and_retrains | Detector statistics, fixed thresholds and triggered replacement dates. |
| 06_feature_importance | Grouped permutation effects on residual demand and price classification. |
| 07_forecast_example | Observed and forecast demand and price labels across a selected week. |
| 08_daytype_shift_error | Associations between fixed-centroid distances, out-of-reference days and forecast error. |
| 09_monthly_both_intervals | Both interval methods overlaid on the same monthly frozen-model series. |

Legend terms include frozen, linear, tree, baseline, `periodic_expanding` (periodic expanding window), `periodic_sliding` (periodic three-year window), `triggered_sliding` (alarm-triggered three-year window), Observed, Forecast, Share, CI width (confidence interval width), pp (percentage points), and `out_of_reference` (outside the fixed training reference).

See the [complete numerical evidence tables](numerical-evidence.md).
