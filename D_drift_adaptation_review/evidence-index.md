# Member D Evidence Index

Supporting evidence for [Report_D.md](Report_D.md). This file sits in `D_drift_adaptation_review/`. Links to `../results/` and `../analysis/` point to the repository's committed results and code (commit `12ee487`). Links to `tables/`, `verification/` and `figures/` point to D's review outputs in this folder. Every value quoted in the report was checked against these files. Percentages are shown to the precision used in the report.

## Report-to-evidence map

| Report content | Evidence section |
|------------------------------------|------------------------------------|
| Online Drift Detection: input detector definition and threshold | [Input detector](#input-detector) |
| Online Drift Detection: error detector, sentinel and timing | [Error detector](#error-detector) |
| Online Drift Detection: first alarms, alarm-day counts, alarm-day MAPE | [Alarm counts and association](#alarm-counts-and-association) |
| Figure 05: detector signals and replacements | [Figure 05 caption fields](#figure-05-caption-fields) |
| Adaptation: schedules, cooldown, budget and replacement dates | [Replacement schedules](#replacement-schedules) |
| Table 1 and final model selection | [Strategy comparison](#strategy-comparison) |
| Figure 02: monthly performance by strategy | [Figure 02 caption fields](#figure-02-caption-fields) |
| Live-Week Forecast and Table 2 | [Live-week estimates](#live-week-estimates) |
| Discussion | [Discussion support](#discussion-support) |
| Before submission | [Open items for review](#open-items-for-review) |

## Input detector

| Check | Evidence | Where to verify |
|------------------------|------------------------|------------------------|
| Daily inputs | Mean NSW demand, mean Sydney temperature, mean Sydney solar radiation and `arcsinh(mean NSW price / 100)` for each market day. | [Detector code](../analysis/experiment.py#L79) |
| Reference standardisation | Calendar-month mean and standard deviation from 2010–2013. The 12 monthly moments are tabulated. | [Reference code](../analysis/experiment.py#L80-L81) · [Monthly moments](tables/input_reference_monthly_moments.csv) |
| Statistic | Daily deviation $r_d$ is the root mean square of the four $z$ values. The detector is the 28-day rolling mean including day $d$ (`min_periods=28`). | [Statistic code](../analysis/experiment.py#L82) |
| Threshold | 2014 empirical 99th percentile = 1.339701 (report: 1.3397). | [Threshold code](../analysis/experiment.py#L83) · [selection.json](../results/selection.json) · [Detector summary](tables/detector_summary.csv) |
| Reproduction | D's independent replay reproduced the threshold, daily statistics and alarms (`input_threshold_reproduced`, `input_statistics_reproduced`, `input_alarms_reproduced` all true). | [Checks](verification/checks.json) · [Replay script](source/replay_detectors.py) |
| Timing | Market-day inputs are known at that day's close. An alarm on day $d$ can only affect decisions for day $d+1$. | [Daily signals](../results/drift_daily.csv) · [Trigger replay check](verification/checks.json) (`all_triggers_use_previous_close_alarm`) |

## Error detector

| Check | Evidence | Where to verify |
|------------------------|------------------------|------------------------|
| Threshold calibration | Daily demand MAPE of the selected tree (`param=31`) fitted on 2010–2013 and scored on 2014 validation days. 28-day rolling mean, 99th percentile = 3.368072% (report: 3.3681%). | [Validation errors](../analysis/experiment.py#L84-L86) · [selection.json](../results/selection.json) |
| Sentinel from 2015 | The fixed demand tree refitted on 2010–2014 (`frozen_tree`). It is never replaced, so it stays separate from the adapted models. | [Refit on 2010–2014](../analysis/experiment.py#L63) · [Frozen predictions](../analysis/experiment.py#L74) · [Sentinel](../analysis/experiment.py#L87-L88) |
| Late-2014 overlap | The error series joins 2014 validation errors and 2015+ sentinel errors before the 28-day rolling mean. The first 27 simulation windows (1–27 January 2015) therefore include some late-2014 validation days. | [Concatenation](../analysis/experiment.py#L89) |
| Reproduction | Sentinel replay: threshold difference 0.0, maximum statistic difference 0.0, 0 alarm mismatches. | [Sentinel replay](verification/sentinel_replay.json) |
| Shared signal | The same error alarm schedules replacements for both the demand and the price model. | [Replacement timeline](tables/replacement_timeline.csv) (`tasks = reg_and_clf`) · [Checks](verification/checks.json) (`same_replacement_days_both_tasks`) |

## Alarm counts and association

| Quantity | Value | Where to verify |
|------------------------|------------------------|------------------------|
| Simulation days | 4,322 complete market days, 1 January 2015 to 31 October 2026. | [Checks](verification/checks.json) |
| First error alarm | 1 January 2015 | [Detector summary](tables/detector_summary.csv) |
| First input alarm | 13 April 2016 | [Detector summary](tables/detector_summary.csv) |
| Error-alarm days | 2,617 (60.55% of days), 29 episodes, longest 1,048 days | [Detector summary](tables/detector_summary.csv) · [Episodes](tables/alarm_episodes_verified.csv) |
| Input-alarm days | 2,628 (60.81% of days), 34 episodes, longest 340 days | [Detector summary](tables/detector_summary.csv) · [Episodes](tables/alarm_episodes_verified.csv) |
| Input alarm only | 882 days | [Joint alarm states](tables/joint_alarm_states.csv) |

Joint states (days, mean daily frozen demand MAPE):

| Input alarm | Error alarm | Days | Frozen demand MAPE |
|---|---|--:|--:|
| No | No | 823 | 2.66% |
| No | Yes | 871 | 4.49% |
| Yes | No | 882 | 2.82% |
| Yes | Yes | 1,746 | 5.13% |

Frozen demand MAPE by input-alarm state: 4.35% on 2,628 alarm days and 3.60% on 1,694 other days. These are means of daily MAPE for `frozen_selected`, not pooled half-hourly MAPE. [Association table](../results/drift_error_association.csv) · [D's recomputation](tables/alarm_error_association_recomputed.csv)

The report deliberately quotes the input-alarm comparison only. The error alarm is defined from the same frozen errors, so a higher MAPE on error-alarm days (4.92% vs 2.74%) follows partly by construction.

## Figure 05 caption fields

- File: [05_drift_and_retrains_review.png](figures/05_drift_and_retrains_review.png), produced by [plot_evidence.py](source/plot_evidence.py). The report's LaTeX refers to it as `figures/drift-and-retrains.png`.
- Top panel: input statistic (28-day mean of daily RMS-z). Bottom panel: frozen sentinel 28-day demand MAPE (%). X-axis: observed market day (AEST).
- Dashed red lines: 2014 99th-percentile thresholds (1.3397 and 3.3681%).
- Vertical lines: the six triggered replacement **effective** dates from the replacement timeline.
- Yellow shading: from the final replacement (15 November 2024) to 31 October 2026, when no triggered budget remains.
- The original [05_drift_and_retrains.png](../results/figures/05_drift_and_retrains.png) has no shading, so the report caption matches only the review version.

## Replacement schedules

| Check | Evidence | Where to verify |
|------------------------|------------------------|------------------------|
| Periodic dates | Both periodic strategies update on 1 January 2016, 2018, 2020, 2022, 2024 and 2026. | [Schedule code](../analysis/experiment.py#L95-L97) · [Timeline](tables/replacement_timeline.csv) |
| Training windows | Expanding uses all valid past rows from 15 January 2010. Sliding uses the preceding three years (`DateOffset(years=3)`). Training ends on the day before the effective date. | [Window code](../analysis/experiment.py#L109-L116) · [Retraining log](../results/retraining_log.csv) · [Checks](verification/checks.json) (`training_through_previous_day`) |
| Trigger rule | Error alarm on day $d$, at least 540 days since the last trigger (clock starts 31 December 2014), fewer than six triggers used. The replacement takes effect on $d+1$. | [Trigger code](../analysis/experiment.py#L98-L101) |
| Triggered dates | 3 Jan 2017, 2 Oct 2018, 9 Jun 2020, 1 Dec 2021, 25 May 2023, 15 Nov 2024. Days since previous trigger: 733, 637, 616, 540, 540, 540. | [Timeline](tables/replacement_timeline.csv) · [Episodes](tables/alarm_episodes_verified.csv) |
| First eligible day | 23 June 2016 (540 days after 31 December 2014). | [Facts](verification/facts.json) |
| Decisions on 2,617 error-alarm days | 6 scheduled a replacement, 1,913 blocked by cooldown, 698 after the budget was exhausted. The remaining 1,705 days had no error alarm. | [Daily decisions](tables/daily_trigger_decisions.csv) · [Facts](verification/facts.json) |
| After the budget | 698 of the 716 days after 14 November 2024 were error-alarm days. | [Facts](verification/facts.json) |
| Retrain counts | Six per task for each adaptation strategy, zero for frozen. | [Retrain counts](tables/retrain_counts.csv) · [Checks](verification/checks.json) (`six_per_strategy_task`) |
| Replay | Replaying the trigger rule on the daily signals reproduces the retraining log. | [Checks](verification/checks.json) (`trigger_replay_matches_log`) |

## Strategy comparison

Values from [strategy_metrics_all_periods.csv](tables/strategy_metrics_all_periods.csv). MAPE, MAE, accuracy and balanced accuracy are pooled over all half-hours in each period (development 175,344, reserved 32,112, full 207,456). The development values match [strategy_selection.csv](../results/strategy_selection.csv). The periodic-expanding rows match [selected_reserved_check.csv](../results/selected_reserved_check.csv).

| Strategy | Period | MAPE | MAE (MW) | Acc | Bal. acc. |
|---|---|--:|--:|--:|--:|
| Frozen | 2015–2024 | 3.7246 | 285.16 | 75.81 | 73.5119 |
| Frozen | 2025–Oct 2026 | 5.8841 | 399.28 | 75.36 | 75.0411 |
| Frozen | Full | 4.0589 | 302.82 | 75.74 | 73.7653 |
| Periodic expanding | 2015–2024 | **3.2163** | 246.43 | 78.09 | **76.9235** |
| Periodic expanding | 2025–Oct 2026 | 4.4703 | 305.97 | 81.27 | 81.2058 |
| Periodic expanding | Full | 3.4104 | 255.64 | 78.59 | 77.6776 |
| Periodic sliding | 2015–2024 | 3.2589 | 249.86 | 77.09 | 75.7835 |
| Periodic sliding | 2025–Oct 2026 | 4.3759 | 303.06 | 81.85 | 81.8270 |
| Periodic sliding | Full | 3.4318 | 258.10 | 77.83 | 76.8642 |
| Triggered sliding | 2015–2024 | 3.2451 | 248.75 | 77.83 | 76.5034 |
| Triggered sliding | 2025–Oct 2026 | 4.3017 | 299.65 | 82.09 | 82.0662 |
| Triggered sliding | Full | 3.4086 | 256.63 | 78.49 | 77.5081 |

Differences quoted in the report (triggered sliding minus periodic expanding):

- 2025–Oct 2026: MAPE 0.1687 points lower, balanced accuracy 0.8605 points higher.
- Full simulation: MAPE 0.0018 points lower. MAE 256.63 vs 255.64 MW, accuracy 78.49% vs 78.59%, balanced accuracy 77.51% vs 77.68%, all favouring periodic expanding.

Selection rule: for each task, choose the strategy with the best 2015–2024 metric (lowest MAPE, highest balanced accuracy) among frozen and the three adaptation strategies. 2025–2026 is a later check only. Result: periodic expanding for both tasks. [Selection code](../analysis/experiment.py#L149-L159) · [selection.json](../results/selection.json) (`final_strategy`)

Improvement over frozen on 2015–2024, periodic expanding: MAPE −0.508 points (−13.6% relative), MAE −38.7 MW, balanced accuracy +3.41 points. [Improvements vs frozen](tables/improvements_vs_frozen.csv)

## Figure 02 caption fields

- File: [02_adaptation_monthly_review.png](figures/02_adaptation_monthly_review.png), from [plot_evidence.py](source/plot_evidence.py). The report's LaTeX refers to it as `figures/adaptation-monthly.png`.
- Top panel: monthly demand MAPE (%). Bottom panel: monthly price balanced accuracy (%). Lines: frozen selected and the three adaptation strategies.
- Grey shading: reserved check, January 2025 to October 2026.
- Monthly values come from [monthly_metrics_ci.csv](../results/monthly_metrics_ci.csv). Monthly confusion counts for the selected models were recovered from saved predictions and match (`selected_monthly_confusion_counts_match_saved_predictions`). [Confusion counts](tables/recovered_monthly_confusion_counts.csv) · [Final checks](verification/final_checks.json)

## Live-week estimates

| Check | Evidence | Where to verify |
|------------------------|------------------------|------------------------|
| Weekly sample | 96 complete seven-day blocks (336 half-hours) under periodic expanding. Blocks start every seven days from 1 January 2025 and from 1 January 2026. | [Live-week code](../analysis/experiment.py#L192-L204) |
| Demand MAPE | Median 4.17%, empirical 2.5th–97.5th percentile 2.33–8.14%. | [Live-week table](../results/live_week_analogues.csv) |
| Price balanced accuracy | Median 80.68%, range 66.40–93.00%. | [Live-week table](../results/live_week_analogues.csv) |
| December 2025 analogue | Week beginning Monday 8 December 2025: MAPE 6.55%, balanced accuracy 87.81%. The four December 2025 blocks range from 6.28% to 11.24% MAPE. | [December analogues](../results/december_week_analogues.csv) · [Week code](../analysis/validation_detail.py#L19-L23) |
| Interpretation | The results file labels these as "historical weekly outcome range, not calibrated future coverage". | [Live-week table](../results/live_week_analogues.csv) |

The live week, 7–13 December 2026, also starts on a Monday.

## Discussion support

- **No fixed alarm rate after 2014.** Both detectors alarm on about 60% of simulation days even though the thresholds are 2014 99th percentiles. The longest error episode runs from 8 September 2023 to 21 July 2026 (1,048 days). [Detector summary](tables/detector_summary.csv) · [Episodes](tables/alarm_episodes_verified.csv)
- **Input alarms without error alarms.** 882 input-only days have mean frozen MAPE 2.82%, close to the 2.66% on days with neither alarm. [Joint alarm states](tables/joint_alarm_states.csv)
- **Constraints on triggered updates.** The last three triggers are exactly 540 days apart, and 698 error-alarm days fall after the budget ran out. [Replacement schedules](#replacement-schedules)
- **Shared demand sentinel.** Only demand errors drive the trigger. No price-specific detector exists in the code. [Trigger code](../analysis/experiment.py#L98-L101)
- **Reanalysis weather.** The course protocol treats target-day weather as known. Member A's evidence index covers this assumption.

## Open items for review

1. **Figure file names.** The LaTeX expects `figures/drift-and-retrains.png` and `figures/adaptation-monthly.png`. Copy `05_drift_and_retrains_review.png` and `02_adaptation_monthly_review.png` under those names when building the PDF.
2. **Rerunning the scripts.** The scripts in `source/` find files relative to the repository root. Put the course CSV at `data/nem_weather_halfhourly_2010_2026.csv`, or set `COMP9417_DATA` to its path, then run, for example, `python D_drift_adaptation_review/source/build_evidence.py` from any folder. A rerun in the course environment (Python 3.11.13, numpy 2.4.6, pandas 3.1.0, scikit-learn 1.9.1) reproduced every table to within 1e-12 and passed all checks. `final_checks.json` is a one-off record from the original local review and still names that review's local folder.
3. **Weekly blocks overlap at the year boundary.** The 2025 block starting 31 December 2025 overlaps the 2026 block starting 1 January 2026 by six days. "96 complete weeks" is still correct, but the weeks are not all disjoint.
4. **Label check depends on the pandas version.** In the course environment (pandas 3.1.0), price labels recomputed from the raw CSV match every stored label. An earlier run under pandas 2.2.3 differed on 1 interval. D's confusion counts use the stored labels in both cases. [Label/runtime comparison](verification/label_runtime_comparison.json)
5. **Reviewer.** Name a team member to recheck this index against the report.
