# Group-authored report worksheet

Specification: maximum 10 main pages, 11 pt, 1.5 spacing; references and appendices excluded. Write the report in your group's own words. This file is a question/evidence checklist, not report prose.

| Section / suggested space | Questions for the group | Evidence |
| --- | --- | --- |
| Introduction / 0.5 page | What decisions need these two forecasts? What exactly is the previous-day price threshold? Which dates, columns and assumptions define the dataset? | `metadata.json`, `data_summary.csv`, original specification |
| Data analysis / 1.25 pages | How do demand, extreme/negative prices and class proportions change? Why normalise profiles? Why the selected k? What do centroid shapes mean, and how do yearly shares change? | `annual_data_summary.csv`, `cluster_selection.csv`, figures 04 and 08 |
| Methodology / 2 pages | Why linear versus boosted trees? What is the anchor? How is midnight handled? Which inputs are known when? What was tuned in 2014? How are the two baselines defined? | `validation.csv`, `validation_baselines.csv`, `selection.json`, model code and audit |
| Results / 2.5 pages | Which models win in 2014? How do all frozen models degrade? Do adaptation gains persist in 2025-26? What do ablations and group importance reveal? How do CI widths differ? | `overall_metrics.csv`, `yearly_metrics.csv`, `monthly_metrics_ci.csv`, `validation_ablation.csv`, figures 01-03,06-07 |
| Drift/adaptation / 1.25 pages | What are references, statistics, cutoffs and alarm dates? Does an input alarm coincide with an error increase? Does triggering outperform scheduled retraining under the six-retrain budget? Does performance justify the extra replacements? | `drift_daily.csv`, `retraining_log.csv`, `strategy_selection.csv`, figure 05 |
| Live forecast / 0.75 page | What MAPE and balanced accuracy does the group predict for 7-13 December 2026? Which numerical interval, seasonal analogy and uncertainty arguments support it? How do final-fit age and holiday/weather patterns alter historical evidence? | `live_week_analogues.csv`, `december_week_analogues.csv`, final manifest, reserved 2025-2026 metrics |
| Discussion / 1.25 pages | Which metrics suit operational demand and changing class balance? Can the detectors establish concept drift? What would genuine forecast weather change? Which improvements would you prioritise and test? | All comparisons; discuss design limitations in README |
| Conclusion / 0.5 page | What are the main measured findings and their practical limits? | Group's own synthesis |

## Required evidence checks

- Include both official baselines in validation and historical comparisons; report MAPE, MAE, accuracy and balanced accuracy.
- Include monthly curves with both CI approaches, explain expected-performance interpretation, day dependence and lack of a formal between-month test.
- Include typical daily profiles and yearly shares, not just clustering scores.
- Compare detector alarm dates and retraining dates; distinguish persistent alarm days from model replacements.
- Report all model/strategy/task retrain counts and training cutoffs. A triggered strategy reaching its budget stops updating.
- Separate 2015-2024 strategy-selection data and 2025-2026 later checking data.
- Analyse group importance alongside feature-removal retraining; neither establishes causality.
- Give each figure a number, caption, axis units and an explicit reference in the group-written text. Explain exact model/period in captions.
- Include a numerical live-week prediction with justified intervals; historical empirical quantiles are not calibrated future coverage.
- Discuss the idealised known-reanalysis weather assumption and real price spikes affecting class balance.
- Cite the course kit, AEMO and Open-Meteo data credits, lecture sources and the official documentation/theory actually consulted by your group. Verify any claimed market event against a primary source; temporal coincidence is not evidence of causation.
- Report generative-AI assistance accurately according to course policy. Everyone should be able to explain the code and results.
- Enter the group's own leaderboard pseudonym (<=20 letters/digits/hyphens), author details and zIDs where required. No real identities are invented by code.
- Check current Moodle announcements, upload report PDF separately from both zip files, and complete the peer review survey.
