# Member A Evidence Index

Supporting evidence for [Report_A.md](Report_A.md). Values come from the repository's committed results and, where marked, read-only checks of the released CSV. Shares in the underlying CSVs use a 0–1 scale. Displayed shares below use percentages.

## Report-to-evidence map

| Report content | Evidence section |
|------------------------------------|------------------------------------|
| Introduction: outcomes, forecast timing and inputs | [Data and classification target](#data-and-classification-target) |
| Data Analysis: coverage, distributions and annual comparisons | [Selected annual rows](#selected-annual-rows) |
| Data Analysis: previous-day price spikes and class shares | [Price and label checks](#price-and-label-checks) |
| Data Analysis: class recalls and ordinary accuracy | [Class share and classifier performance](#class-share-and-classifier-performance) |
| Data Analysis and Figure 04: normalised daily shapes and clustering | [Day types and Figure 04](#day-types-and-figure-04) |
| Data Analysis and Figure 08: distance, error and alarm overlap | [Distance, error, and Figure 08](#distance-error-and-figure-08) |

## Data and classification target {#data-and-classification-target}

| Check | Evidence | Where to verify |
|------------------------|------------------------|------------------------|
| Coverage and completeness | 295,104 half-hours, 18 numeric variables, 6,148 complete market days with 48 rows each. Read-only CSV check found 0 missing or non-finite numeric values, 0 duplicate timestamps, and a regular 30-minute grid. | [Run metadata](results/metadata.json) · [Data dictionary](data/README.md) |
| Market timing | 1 January 2010 through 31 October 2026 by market day. Timestamps run from `2010-01-01 00:30` to `2026-11-01 00:00`. Fixed AEST (UTC+10) year-round. Timestamp `00:00` ends the preceding market day. | [Data dictionary](data/README.md) · [Official day-ahead functions](harness/dayahead.py) |
| Forecast inputs | Forecast the next 48 half-hours after the current market day closes. Use demand and prices up to that close and target-day calendar and weather inputs. The course treats target-day reanalysis weather as available, an idealised assumption for operational forecasting. | [Course specification, p. 2](specs/project_spec.pdf#page=2) · [Official input split](harness/dayahead.py#L31) |
| NSW operational demand | Mean 7,918.31 MW, median 7,838.61 MW, min–max 2,581.84–14,579.86 MW. | [Descriptive statistics](results/data_summary.csv) |
| NSW spot price | Mean 76.17 AUD/MWh, median 53.11 AUD/MWh, min–max −587.71–17,500.00 AUD/MWh. Raw CSV count: 6,160 negative intervals (2.09%). | [Descriptive statistics](results/data_summary.csv) · [Annual statistics](results/annual_data_summary.csv) |
| Positive class | For each target-day half-hour, compare its observed price with the arithmetic mean of all 48 prices on the preceding market day. Class 1 requires strict `>`. Equality is class 0. The model's `0.5` probability cutoff is a separate decision rule. | [Official target](harness/dayahead.py) · [Training configuration](my_package/training_config.json) |

### Selected annual rows {#selected-annual-rows}

| Market year | Mean NSW demand (MW) | Mean NSW spot price (AUD/MWh) | Negative-price share | Positive-class share |
|---------------|--------------:|--------------:|--------------:|--------------:|
| 2010 | 8,807.19 | 30.89 | 0.04% | 46.05% (see denominator check) |
| 2014 | 7,917.81 | 42.78 | 0.00% | 48.62% |
| 2020 | 7,709.76 | 59.89 | 0.20% | 38.67% |
| 2021 | 7,551.97 | 72.60 | 2.41% | 41.28% |
| 2022 | 7,608.45 | 182.71 | 2.87% | 48.24% |
| 2025 | 7,496.70 | 103.32 | 13.07% | 46.40% |
| 2026, January–October | 7,554.74 | 79.74 | 3.80% | 51.91% |

Source [annual_data_summary.csv](results/annual_data_summary.csv). A like-for-like January–October check on the released CSV gives 2025 negative-price and positive-class shares of 11.11% and 46.35%, respectively. The two shares have different thresholds and can move independently.

### Price and label checks {#price-and-label-checks}

- The committed annual table includes the first 48 intervals of 2010 as class 0 because the previous day's threshold is unavailable. Table share: 8,068 / 17,520 = 46.05%. Among intervals with an available threshold: 8,068 / 17,472 = 46.18%. Check the intended denominator before using this row. [Annual table code](analysis/supplement.py#L13)
- Exact equality check, `2017-05-14 18:30` AEST: the observed price and the official preceding-day mean are both 85.04 AUD/MWh, so the harness assigns 0. The vectorised analysis produces 85.03999999999999 for that mean and assigns 1. Record which convention underlies any exact count. [Official target](harness/dayahead.py#L40) · [Vectorised target](analysis/experiment.py#L43)
- Illustrative spike check on the original CSV: on 2 May 2024, the largest half-hour price was 5,278.95 AUD/MWh and the daily mean was 208.14 AUD/MWh. A sensitivity calculation replacing only that interval with the daily median of 83.53 would lower the following day's threshold by `(5,278.95 − 83.53) / 48` to 99.90 AUD/MWh. The 3 May positive count is 4 of 48 under the observed threshold and 39 of 48 in the sensitivity calculation. The observed data and training use the original prices.

### Class share and classifier performance {#class-share-and-classifier-performance}

The selected expanding-window classifier uses the same fit for both years below. That fit first predicts on 1 January 2020, and the following replacement takes effect on 1 January 2022. Read-only reaggregation uses the committed interval-level truths and predictions, grouped by the market date after subtracting 30 minutes from each timestamp. Class recall is the fraction correctly classified among observations of that true class. [Selected interval predictions](results/selected_predictions.csv.gz) · [Retraining dates](results/retraining_log.csv)

| Market year | Half-hours | Actual class 1 | Class 0 recall | Class 1 recall | Accuracy | Balanced accuracy |
|-----------|----------:|----------:|----------:|----------:|----------:|----------:|
| 2020 | 17,568 | 38.67% | 83.28% | 71.97% | 78.90% | 77.62% |
| 2021 | 17,520 | 41.28% | 81.67% | 69.29% | 76.56% | 75.48% |

Interpretation check for C: if `p` is the true positive-class share and `R0`, `R1` are the two recalls, accuracy is `(1 − p) × R0 + p × R1` and balanced accuracy is `(R0 + R1) / 2`. The class mix can change accuracy through the weights. In this comparison both recalls also fall, so the measured change includes a change in within-class performance. [Official metric definitions](harness/dayahead.py)

## Day types and Figure 04 {#day-types-and-figure-04}

| Check | Evidence | Where to verify |
|------------------------|------------------------|------------------------|
| Representation | Each complete market day contributes 48 NSW demand values divided by their own day's mean. The resulting curve has mean 1 and expresses relative shape. | [Clustering code](analysis/experiment.py#L160) |
| Fixed reference | Fit PCA and k-means on 1,461 days in 2010–2013. Apply the same transformation and fitted centres to later days. Five PCA components retain 96.24% of training variance. | [Clustering code](analysis/experiment.py#L160) · [Selection configuration](results/selection.json) |
| Choice of k | Highest training silhouette is 0.41244 at `k=2`. The scores for `k=3, 4, 5, 6` are 0.34320, 0.30731, 0.33516, and 0.32279. Silhouette uses a fixed-seed sample of 1,000 training days. | [Candidate scores](results/cluster_selection.csv) |
| Profile shape | Cluster 0 has 794 reference days and a peak of 1.178× its daily mean at 18:00 interval start. Cluster 1 has 667 reference days and a broader daytime plateau, peaking at 1.133× at 15:30 interval start. | [Daily assignments](results/daytypes.csv) · [Back-projected centres](results/cluster_profiles.csv) |
| Yearly shares | Cluster 0 share rises from 50.96% in 2010 to 84.15% in 2020, 98.63% in 2025, and 100% in January–October 2026. | [Annual cluster shares](results/cluster_year_shares.csv) |

### Figure 04 caption fields

- Left panel x-axis: half-hour interval **start** in AEST, 00:00 to 23:30. Y-axis: NSW demand divided by the day's mean, unitless. Lines: two k-means centres projected back from PCA space.
- Right panel: share of complete market days assigned to each fixed cluster by year. The 2026 point covers January–October.
- Refer to the 2010–2013 fixed reference in the caption. [Figure 04](results/figures/04_daytypes.png)

## Distance, error, and Figure 08 {#distance-error-and-figure-08}

- An out-of-reference day has Euclidean distance to its nearest centre above the **99th percentile of the 2010–2013 training distances** (about 0.58594 in PCA space). Nearest-centre assignment is made for every day. In January–October 2026, all 304 days were assigned to Cluster 0 and 223 of 304 were out of reference. The same months in 2025 had 300 of 304 Cluster 0 days and 232 of 304 out of reference. [Daily assignments](results/daytypes.csv) · [Cutoff calculation](analysis/experiment.py#L169)
- The within-cluster comparison also changes over time. In Cluster 0, frozen selected demand MAPE was 2.49% in 2015 (222 days) and 6.29% in 2025 (360 days). Cluster 1 had only five days in 2025 and zero in the 2026 partial year. Show the sample size when comparing clusters. [Errors by year and cluster](results/cluster_error.csv)

| Group in historical simulation | Days | Frozen demand MAPE | Frozen price accuracy |
|-----------------|------------------:|------------------:|------------------:|
| Within day-type reference | 2,723 | 3.32% | 74.82% |
| Outside day-type reference | 1,599 | 5.31% | 77.30% |
| Input alarm inactive | 1,694 | 3.60% | 77.05% |
| Input alarm active | 2,628 | 4.35% | 74.89% |

Group values are means of daily metrics for `frozen_selected` over January 2015–October 2026. The classification column is ordinary accuracy. Group comparisons are descriptive and may reflect time, season, and group composition. Joining the 4,322 frozen daily scores to day-type distances gives a pooled Pearson correlation of 0.499 between distance and demand MAPE. This calculation uses one observation per market day and no seasonal or trend adjustment. [Drift and error table](results/drift_error_association.csv) · [Daily metrics](results/daily_metrics.csv) · [Day-type distances](results/daytypes.csv)

### Figure 08 caption fields

- Left panel: one point per market day. X-axis is distance to the nearest fixed training centre in PCA space. Y-axis is the frozen selected demand model's daily MAPE (%).
- Right panel: yearly mean daily MAPE (%) and yearly proportion of days outside the training reference (%). Period: January 2015 to October 2026.
- The day type is based on observed demand and is joined to errors for retrospective analysis. [Figure 08](results/figures/08_daytype_shift_error.png)

### Detector and December checks for D

- Day-type distance and the input alarm use different inputs and cutoffs. The input alarm is a 28-day mean of the daily RMS of four inputs standardised against their 2010–2013 calendar month: mean NSW demand, Sydney temperature and solar radiation, and transformed mean NSW price. Its cutoff is the 2014 P99 of about 1.33970. The simulated triggered strategy uses the separate frozen-demand error alarm. [Detector code](analysis/experiment.py#L77) · [Daily alarms](results/drift_daily.csv)
- Same-day join of input alarms with day types: alarm active and outside reference 1,222 days, alarm active and within reference 1,406, alarm inactive and outside reference 377, and alarm inactive and within reference 1,317. The two signals overlap and also capture different days. [Daily alarms](results/drift_daily.csv) · [Day types](results/daytypes.csv)
- December context: 24 seven-day blocks beginning 1, 8, 15, or 22 December across 2020–2025, drawn from the selected historical simulation. The four 2025 reserved blocks range from 6.28% to 11.24% MAPE and 75.40% to 93.81% balanced accuracy. The 2025 block beginning 8 December has 6.55% MAPE and 87.81% balanced accuracy. Treat the weeks as historical seasonal evidence. The forecast origin and weekday alignment can differ from the live week, and future interval coverage would require separate calibration. [December analogues](results/december_week_analogues.csv) · [Week selection code](analysis/validation_detail.py#L19)
