# What the project asks you to do

At the end of each day, use the market history available by then and the next day's weather supplied under the project rules to forecast NSW electricity demand and the price class for all 48 half-hours of the next day. Study why performance degrades as the market changes over more than a decade and when retraining helps.

## 1. Distinguish the two prediction tasks

For regression, predict NSW demand in MW for each half-hour tomorrow. For classification, predict whether tomorrow's NSW price in each half-hour will be strictly above the average price across today's 48 half-hours. A price equal to that threshold has class 0. The benchmark for each of tomorrow's half-hours is the same daily mean.

If today's mean price is 100 and tomorrow's observed price for a half-hour is 120, its true label is 1. Prices of 80 and 100 give label 0. One extreme price today can raise the common threshold enough to produce many class-0 labels tomorrow. Examine how class proportions change over time.

## 2. Time boundaries and leakage

Timestamps mark interval ends. The 1 November market day runs from 00:30 on 1 November through 00:00 on 2 November, inclusive, for 48 rows. Subtract 30 minutes before extracting the date. Grouping by the raw timestamp date assigns the midnight row to the wrong day.

For target day T, use market observations only from completed days before T. The 12 target-day weather columns and calendar information are allowed. Target-day actual demand, prices, daily mean demand and realised day type are unavailable. Lag 1 uses the same slot 48 rows earlier, and lag 7 uses the same slot 336 rows earlier. The project assumes target-day weather is known.

## 3. Required research and deliverables

| Requirement | Question | Current implementation |
|---|---|---|
| Two regression families | Which predicts demand better, and why? | Ridge and histogram gradient boosting regression |
| Two classification families | Which handles changing price classes better? | Logistic regression and histogram gradient boosting classification |
| Two baselines | How much do the models improve on the same half-hour yesterday and last week? | `experiment.py`, `dayahead.py` |
| Day types | What shapes recur across daily 48-point curves, and how do their proportions change? | Fixed PCA and k-means |
| Monthly degradation and intervals | Does the frozen model degrade, and how uncertain are monthly performance estimates? | `monthly_metrics_ci.csv` |
| Two drift detectors | Do inputs shift, and do prediction errors rise? | RMS input z-score and frozen demand error |
| At least three adaptation strategies | Which retraining strategy works, and is drift-triggered retraining worthwhile? | Frozen, periodic expanding, periodic sliding and triggered sliding |
| Live-week performance estimates | How well do you expect the final models to perform on a new week, and why? | Historical and December week analogues. The group makes the final estimate. |
| Runnable final model package | Can the fitted models make compliant daily predictions offline? | `my_package` and `submission.zip` |

## 4. Three-stage timeline

1. Train on 2010–2013 and use 2014 to choose algorithms, features and hyperparameters. Refit the frozen models on 2010–2014. Minimise demand MAPE and maximise price balanced accuracy. Preserve chronology in the split.
2. Simulate January 2015 through October 2026 in time order. Keep frozen copies of all stage-one models and compare adaptation strategies for the selected model in each task. A replacement can train only through the day before it takes effect. The limit is six replacements per model, strategy and task. A close-of-day alarm can first affect the next day's forecast. The current approach chooses strategies on 2015–2024 and checks them on 2025–2026.
3. Choose the final strategies and fit through 2026-10-31. Both tasks currently use periodic expanding windows, so final fitting uses all valid history. During the live week, load the model, compute features and forecast each day with fixed parameters.

## 5. How to work through the implementation

1. Read the specification and match each marking criterion to a table, figure or method.
2. Start with `my_package/model.py`. Trace all 79 features and verify which market inputs are available at forecast time.
3. Read `train.py` for residual regression, the classification label and the final training period.
4. Follow tuning, freezing, detection and retraining in `analysis/experiment.py`. Read `analysis/supplement.py` for ablation.
5. Use `results/` to compare performance and decide whether six retrains are justified. Keep the development selection period separate from the full-history summary.
6. Interpret intervals as uncertainty about expected performance under comparable conditions. The monthly sample mean is already observed. Resampling whole days preserves within-day dependence and leaves cross-day dependence unmodelled.
7. Read the [code and results guide](code-and-results.md). Write the report as a team. Develop your own live-week MAPE and balanced-accuracy point and interval estimates, and explain how seasonality, the age of the fitted model, price extremes and weather assumptions affect them.
8. Reproduce the work in the original project's pinned environment and check the actual ZIP. Fill in the member details and anonymous team alias, submit the PDF, `code.zip` and `submission.zip` separately, and complete individual peer assessment.

## 6. Interpretation checks

- Input shift in P(X) and change in P(Y|X) are distinct. A market event and an alarm in the same year establish timing, while causal attribution needs additional evidence.
- Demand MAPE is expressed as a percentage. Differences in balanced accuracy are expressed in percentage points.
- Recompute overall balanced accuracy from true and predicted labels across the full period. A simple average of monthly balanced accuracies can give a different value.
- Live-week scores and the report's live-week forecast are worth 10 marks each. The written forecast is assessed on its reasoning.
- The checker's last 14 days may overlap with final training. Use it to verify execution and format.
- Prioritise complete analysis over a large algorithm inventory. Include key evidence within the 10-page main report because markers may skip appendices.
