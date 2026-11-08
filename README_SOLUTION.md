# COMP9417 reproducible implementation

This directory contains executable code and measured evidence for the project. The original kit files are preserved. The group must write its own report under the specification's generative-AI rule (page 10); no AI-written submission report is included.

## Environments

Use the existing conda environments requested by the user:

- `2026t3-arm`: native ARM experiments and figures. Python 3.12; experiment versions recorded in `results/metadata.json`.
- `2026t3`: Python 3.11 with course-pinned NumPy/pandas/SciPy/scikit-learn/joblib/pyarrow, used for final training and the official zip checker. The final training manifest records actual versions.

No extra independent environment is needed. No additional data are downloaded.

## Reproduce

Run commands from this project-kit directory. Activate the named conda environment first.

```bash
conda activate 2026t3-arm
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
python analysis/experiment.py
python analysis/supplement.py
python analysis/validation_detail.py
python analysis/tables.py
python analysis/plots.py
```

Initial experiments fit 2010-2013 and select on 2014. Frozen models are refitted on 2010-2014. All simulation forecasts cover January 2015-October 2026 with day-ahead lags only. Final strategy selection uses 2015-2024, retaining 2025-2026 as a later check. `analysis/package.py` copies the measured selection into the package configuration, trains, audits, and creates the zip:

```bash
conda activate 2026t3
python analysis/package.py
python analysis/audit.py
python check_submission.py submission.zip
```

Use `python my_package/train.py data/nem_weather_halfhourly_2010_2026.csv` to rebuild only the frozen final artifacts from their included configuration. The experiment configuration is fixed; seeds are 9417. The checker uses the last 14 released days and is a smoke test, generally in-sample, not a future-performance estimate. Prediction reads only its supplied data and fitted artifacts, writes nothing and uses no network.

## Organisation

| Path | Purpose |
| --- | --- |
| `my_package/model.py` | Shared causal feature code; stateless `Forecaster` |
| `my_package/train.py` | Final artifact reproduction, independent of analysis code |
| `my_package/training_config.json` | Measured Stage 1 / strategy choices |
| `my_package/artifacts/` | Fitted model and provenance manifest |
| `analysis/experiment.py` | Model selection, chronological simulation, detectors, CIs, PCA/clustering, importance |
| `analysis/supplement.py` | Validation feature ablations, threshold sensitivity, descriptive statistics |
| `analysis/plots.py` | Labelled figures from result tables |
| `analysis/audit.py` | Causal parity, future-data invariance, day boundaries, output schema, retrain-budget tests |
| `results/` | Machine-readable tables, figures, provenance and checker output |
| `REPORT_WORKSHEET.md` | Questions and evidence pointers for the group's own writing |
| `submission.zip` | Final model package, no report |
| `code.zip` | Source code and generated evidence, no CSV or PDF |

## Modelling decisions implemented

- Ridge and logistic regression use standardisation fitted on training only; histogram gradient boosting models nonlinear weather/lag interactions without scaling. Demand models predict residuals relative to the equal-weight yesterday/last-week anchor. No model receives tomorrow's realised demand or price.
- Calendar terms follow interval-start AEST dates; midnight belongs to the preceding market day. Weather is tomorrow's reanalysis, permitted by the specification. Market lags are one, two, seven and fourteen whole days; same-slot seven-day means and yesterday's daily means use completed days only.
- Price inputs use `arcsinh(price/100)` to preserve negative prices while reducing extreme scale. Actual values and target thresholds are never clipped. The decision threshold remains 0.5; sensitivity is recorded on 2014 only.
- Monthly output includes all four required metrics, independent-half-hour normal CIs, price accuracy Hoeffding CIs, and 1,000 whole-day bootstrap CIs. Day blocks have equal length, so resampling daily means is algebraically identical to concatenating sampled days. Seeds are fixed.
- Day types use mean-normalised demand profiles, PCA retaining 95% training variance, and k-means selected by training silhouette over k=2..6. Both fits remain fixed from 2010-2013. Realised tomorrow clusters are never model features.
- Input detector: 28-day mean of daily RMS z-scores for NSW mean demand, Sydney temperature/solar and transformed mean price. Monthly reference moments use 2010-2013. Threshold is the 2014 99th percentile.
- Error detector: 28-day mean frozen selected-regressor daily MAPE; threshold is the 99th percentile of 2014 validation rolling errors. This fixed sentinel is monitored throughout deployment; it is not the adapted model's error. Both daily statistics become available only at close.
- Periodic replacements take effect on January 1 of 2016, 2018, 2020, 2022, 2024 and 2026. Expanding uses all past training rows; sliding uses the past three years. Triggered sliding uses an error alarm with a prespecified 540-day cooldown and at most six replacements; a close-of-day alarm takes effect the next day. Each task's preprocessing/model is refitted together on each occasion.
- Final strategy is selected separately per task using development-period MAPE / balanced accuracy. Stage 3 refits on all released data for expanding/frozen choices, or the last three years for sliding choices. This is a new final fit, not a claim that the historical strategy retrained on 31 October 2026.

## Limits to address in your report

The small hyperparameter grid is a computational trade-off. The threshold-sensitivity study is diagnostic; its best result is not silently substituted after simulation. Group importance permutes whole days on 2014 and describes the model component; the demand anchor remains fixed. Correlated groups and unrealistic permutations limit causal interpretation.

Monthly intervals estimate expected performance under similar conditions, not uncertainty about the exact observed monthly average. The iid intervals neglect within-day dependence; day bootstrap still neglects dependence between days. Input shifts, errors and cluster distances cannot alone identify changes in conditional relationships. Cooldown/budget exhaustion can prevent alarms from causing replacements. Reanalysis weather and a single live week limit operational conclusions.

`live_week_analogues.csv` contains recent historical weekly outcome ranges, not guaranteed confidence coverage for December 2026. The group should assess seasonal mismatch, fitting-origin age and December holiday/weather risk before stating its own forecast. Model/strategy selection has used simulation development results; report 2025-2026 checks separately and avoid calling the whole simulation an unbiased final test.

The macOS checker does not certify Linux resource limits. The package uses ordinary CPU scikit-learn models and the required interface, but Linux execution remains a platform limitation until tested there. Marks and leaderboard position are not guaranteed.
