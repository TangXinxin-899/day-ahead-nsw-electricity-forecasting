# Five-Member Work Allocation

The code, models, and experiments have already been run. The remaining work focuses on checking results, analysing evidence, writing the report, and preparing the final submission.

English version of the [Chinese work plan](../五人完整分工.md). Members appear in the order D, A, B, C, E; responsibilities are unchanged.

## Members

The five members are referred to as A, B, C, D and E. To protect privacy, the repository does not record members' real names or zIDs; GitHub accounts are listed in the overview table below. Record actual contributions in the contribution log.

## 1. Working Principles and Overview

The five members do not need to implement five separate modelling systems. Use the existing models and results as a common baseline. Check evidence against the marking criteria, develop the explanations, write the report yourselves, and ensure that the final code and report agree. Each member owns a core area and reviews another area. Everyone must understand the whole project.

| Member (GitHub) | Main responsibilities | Support and review | Report ownership |
|---|---|---|---|
| D ([@TangXinxin-899](https://github.com/TangXinxin-899)) | Initial approach design, code framework, and core implementation; model and experiment runs; technical review, final packaging and submission; both drift detectors, adaptation strategies, online timing, and the six-retrain budget | A reviews input/day-type evidence; B/C check timing, metrics, and strategies; B assists with artifact rebuilding and execution checks; E verifies the three-stage protocol | General Methodology; drift and adaptation; organise the team's Live-Week Forecast decision |
| A ([@lenovocarry](https://github.com/lenovocarry)) | Data overview, target/class proportions, PCA and day types, figures, and source checks | Help D interpret input changes; deliver independently written sections to E | Introduction and Data Analysis |
| B ([@gfreya0420-del](https://github.com/gfreya0420-del)) | Regression, residual anchor, demand degradation, ablation/importance, and both MAPE interval methods | Independently review D's demand-adaptation results; provide demand live-week evidence; assist with artifact rebuilding and execution checks | Regression methods/results and demand uncertainty |
| C ([@MairthSwift](https://github.com/MairthSwift)) | Classification, label/probability thresholds, class proportions, Acc/BalAcc, classification ablation, and intervals | Independently review D's classification-adaptation results; provide classification live-week evidence; help E check formatting | Classification methods/results and price uncertainty |
| E ([@520zhoubinbin](https://github.com/520zhoubinbin)) | Collect and integrate sections, organise the report, standardise terminology/format/references, check repetition, sources, and original expression, and coordinate revisions and approval | Verify the three-stage protocol; cross-check numbers and versions against A/B/C/D's evidence; refer technical decisions to the relevant owner | Integrate the full report; coordinate Discussion/Conclusion and independently organise the team's agreed conclusions |

Each member supplies their own writing and evidence. E integrates it; the relevant technical owner verifies conclusions. Record contributions according to work actually completed.

## 2. Individual Tasks, Evidence, and Acceptance Criteria

### D: Technical Integration, Drift and Adaptation, and Final Delivery

Completed work:

- **Initial approach design, code framework, and core implementation:** developed the implementation approach, built the foundational code structure, and wrote the initial code version to support subsequent analysis and collaboration.
- Trained models and ran experiments, producing the final models and existing results.

#### Technical integration and final delivery

1. Preserve the current baseline commit. Review source changes to ensure that training and inference share `features`, midnight is assigned to the correct market day, lag1/lag7 are correct, and the price target uses the previous day's mean.
2. Bring together B's demand evidence, C's classification evidence, A's seasonal analogues, and E's material on training age/adaptation limitations. Convene a meeting for the team to decide live-week MAPE and BalAcc point predictions, intervals, and reasoning. Do not treat historical 2.5th/97.5th percentiles as guaranteed future coverage.
3. **D leads, B assists:** rebuild artifacts only when necessary. Check consistency between the manifest, configuration, features, and training cutoff. Rerun the audit and the checker on the actual zip to be submitted. Where possible, verify resource limits in an allowed Linux environment; explicitly state any untested limitations.
4. Complete the final submission: keep the PDF report, full source-code zip, and `submission.zip` separate; enter member details and a pseudonym of at most 20 letters, digits, or hyphens; retain submission confirmation and remind everyone to complete peer review.

**Deliverables:** technical checklist, final execution logs and manifest, the team's agreed live-week prediction record, and all three final submission files.

**Evidence:** `my_package`, `harness/dayahead.py`, `audit.json`, `submission_check.log`, `selection.json`.

**Acceptance:** E checks report/file version correspondence; A/B/C independently review detection and the final strategy; D checks that the zip loads. Do not describe potentially in-sample checker scores as generalisation performance.

#### Drift detection and model adaptation

1. State each input/error detector's reference period, monitored statistic, 28-day window, 2014 99th-percentile threshold, and end-of-day observation time.
2. Explain that the error detector continuously monitors a frozen demand-model sentinel, rather than the error of each adapted model. The input detector includes market values observed by the end of that day, which are valid historical information for the following day's forecast.
3. Align alarm onset/persistent alarm days with actual replacement dates. Explain next-day activation, the 540-day cooldown, the six-retrain budget, and the halt in updates once the budget is exhausted. Persistent alarms are not repeated retrainings.
4. Compare frozen models, periodic expanding windows, periodic three-year sliding windows, and triggered three-year sliding windows. Count retrainings separately for each task and strategy. The final training day must precede the replacement's effective date. Assess whether triggering beats periodic retraining under the same budget; do not claim that it saved retrainings when it did not.
5. Explain that final strategy selection uses 2015–2024, with 2025–2026 reported separately. A slightly better full-simulation MAPE for triggered sliding does not automatically overturn the periodic-expanding strategy selected on the development period.
6. Collect limitations for Discussion/Conclusion: P(X) differs from P(Y|X); an error alarm alone does not establish concept drift; weather is idealised; the grid and live week are limited; cooldown and budget constraints matter. Discuss these with the relevant owners, who write their own explanations.

**Deliverables:** drift/retraining timeline, retraining-count and strategy-comparison tables, captions for Figures 02/05, independently written adaptation/discussion material, and questions for team discussion.

**Evidence:** `drift_daily`, `alarm_episodes`, `retraining_log`, `strategy_selection`, `development_reserved_summary`, `selected_reserved_check`.

**Acceptance:** A reviews input changes and day-type links; B/C independently check timing, budgets, and both tasks' metrics; E checks references and consistency between the report and tables.

### A: Data and Day-Type Analysis

1. Check coverage, completeness, units, AEST without daylight saving, and interval-end timestamps. Summarise demand/price statistics, negative prices, and spikes; do not remove genuine extremes.
2. Analyse annual positive-class proportions. Explain how a price spike yesterday raises the common threshold for the following day. Distinguish changing class proportions from changing model ability.
3. Explain why normalising each day by its own mean focuses on profile shape. PCA/k-means are fitted only on 2010–2013 and then kept fixed. Explain retained variance and the training silhouette evidence for k=2; do not reselect k using later results.
4. Interpret both clusters through typical profiles and annual shares. Relate distances/out-of-reference shares to frozen-model errors and compare them with D's input alarms. Do not use tomorrow's realised day type as a forecasting input.
5. Check data sources and background explanations. Claims that a particular market event caused drift require primary evidence and a distinction between association and causal support. Help D examine historical December analogues.

**Deliverables:** independently written Data Analysis draft, data/day-type evidence table, captions for Figures 04/08, source list, and necessary references.

**Evidence:** `annual_data_summary`, `cluster_selection`, `cluster_profiles`, `cluster_year_shares`, `daytypes`, `cluster_error`, `drift_error_association`.

**Acceptance:** D reviews the fixed reference and association interpretation; C reviews the class-proportion definition.

### B: Regression and Demand Uncertainty

1. Explain the Ridge and HistGradientBoostingRegressor families, training-only standardisation, nonlinear tree interactions, and the rationale and limitations of the search grid.
2. Study the anchor and residual labels. Confirm that the anchor is added back to the final forecast. Compile 2014 MAPE/MAE for both models and both baselines.
3. Report yearly and monthly degradation of the frozen linear/tree models and choose representative forecast plots. Separate the full simulation, development period, and reserved period; do not select only favourable months.
4. Interpret demand ablations and grouped importance. The anchor stays fixed, correlated features limit interpretation, and every number must be traceable to a table.
5. Handle demand MAPE intervals using the independent-half-hour normal approximation and 1,000 whole-day bootstrap draws. Explain within-day/between-day dependence, within-month stability, the estimand, and limitations of comparisons between months. Agree on notation and units with C.
6. Give D a candidate demand live-week point prediction, range, and supporting evidence. The team finalises the prediction; a candidate is not a performance guarantee.
7. Assist D with rebuilding artifacts and checking consistency between the manifest, configuration, features, and training cutoff. Help run the audit and checker on the actual submission zip, verify resource limits in an allowed Linux environment, and retain logs and untested limitations.

**Deliverables:** independently written regression methods/results, validation and annual tables, demand material for Figures 01/03/06/07/09, candidate forecast evidence, and records of assistance with rebuilding/execution checks.

**Evidence:** `validation_all_metrics`, `validation_baselines`, `yearly_metrics`, `monthly_metrics_ci`, `validation_ablation`, `feature_importance`, `live_week_analogues`.

**Acceptance:** C recalculates or checks at least one month's metrics; D reviews the feature/anchor explanation.

### C: Classification and Price Uncertainty, with Formatting Support for E

1. Define the target as tomorrow's price being **strictly above the previous day's mean**, rather than a change between consecutive intervals. Equality is class 0. Both baselines use the same previous-day-mean threshold.
2. Explain LogisticRegression and HistGradientBoostingClassifier, standardisation, and tuning. Distinguish the changing daily label threshold from the fixed model probability threshold of 0.5.
3. Report 2014, historical-simulation, and reserved-period Acc and BalAcc. Explain why class proportions affect Acc. Follow the official rule for single-class periods. Pooled BalAcc cannot be obtained by averaging monthly BalAcc.
4. Interpret classification ablation, importance, and the 2014 probability-threshold sensitivity analysis. Do not silently select a better threshold after inspecting the simulation.
5. Handle price-accuracy intervals using independent binomial-normal/Hoeffding methods and whole-day bootstrap. The required monthly interval plots use Acc; do not apply these formulas directly to BalAcc.
6. Give D a classification live-week candidate point prediction/range and class-proportion risks. Help E check formatting, figure numbers, units, in-text references, the 10-page limit, 11 pt font, and 1.5 spacing. Members write and revise their own report text.

**Deliverables:** independently written classification material, tables/captions, candidate forecast evidence, and a final formatting issue list.

**Evidence:** `validation_all_metrics`, `classification_threshold_sensitivity`, `annual_data_summary`, `monthly_metrics_ci`, `selected_reserved_check`.

**Acceptance:** B checks class labels and pooled BalAcc; A reviews the class-proportion explanation; D checks the interface.

### E: Report Integration and Original Expression

1. Collect A/B/C/D's independently written sections, figures, evidence, references, and revision records. Identify gaps and integrate the material into the required structure. Return missing technical content to its owner for completion.
2. Coordinate transitions and remove repeated background/results descriptions. Standardise definitions, terminology, symbols, units, periods, figure/table numbering and captions, and reference style. Check reported numbers against the final results and model version.
3. Address concerns about AI-generated writing by checking that members understand and can explain their text. Return material of unclear origin or copied generated text to its author to write independently from actual analysis. Do not use AI to generate or paraphrase report prose to pursue detector scores, and do not promise a detection percentage.
4. Address duplication by flagging repeated passages, close copying, excessive quotation, and missing attribution. Consolidate internal repetition and ask authors to reorganise their reasoning from understanding and add references. Do not merely replace words to conceal a source; preserve evidence and provenance.
5. Collect the team's limitations and main conclusions for independently written Discussion/Conclusion material. A/B/C/D provide live-week numbers, which the team confirms. E integrates the section without inventing numerical results or conclusions.
6. With C, check the main report's limit of 10 pages, 11 pt font, and 1.5 spacing. Keep essential marking evidence in the main text. Check references, figures/tables, and in-text citations, and deliver the final PDF to D.
7. Maintain the report revision/action list and obtain each technical owner's approval of their material. E coordinates revisions; authors remain responsible for the correctness of their sections.
8. **Verify the three-stage protocol:** 2010–2013 training/2014 selection; 2010–2014 frozen-model refitting; 2015–2024 strategy selection/2025–2026 checking; final training through 2026-10-31. Check that code, configuration, results, and report use consistent temporal splits, and refer discrepancies to the relevant owner for correction.

**Deliverables:** three-stage verification record, integrated draft, structure/repetition/source/reference issue list, figure/table index, revision record, and final PDF approved by the team.

**Acceptance:** D checks consistency with code/models/strategies; A/B/C confirm their technical material; C independently reviews formatting.

## 3. Coverage of the Marking Criteria

| Official criterion | Marks | Lead | Support |
|---|---:|---|---|
| Methodology and baselines | 12 | D | E verifies the three stages; B/C cover their model methods; everyone checks leakage |
| Regression | 12 | B | D/C |
| Classification | 12 | C | D/A/B |
| Day-type analysis | 10 | A | D |
| Degradation and drift detection | 15 | D: detection; B/C: task-specific degradation and intervals | A: inputs/day types; E: integration |
| Adaptation | 12 | D | Independent review by A/B/C; E integrates |
| Written live-week forecast | 10 | D coordinates the decision | A: seasonality; B: demand; C: classification; D: timing; E: integration |
| Presentation | 7 | E integrates; C checks | Everyone owns their figures and independently written text |
| Model live evaluation | 10 | D delivers the package | B assists with rebuilding/checks; everyone reviews; future scores are not guaranteed |

The report contributes 90 marks and the live model evaluation 10. Leaderboard bonuses are separate, but the project mark is capped at 100. Do not allocate work mechanically by pages or marks: completed implementation, review, and final delivery all count as actual contributions.

## 4. Suggested Main-Text Allocation: 10 Pages

| Content | Page budget | Writing responsibility |
|---|---:|---|
| Introduction | 0.5 | A |
| Data Analysis, including day types | 1.25 | A |
| Methodology | 1.75 | D: protocol/features and detector/adaptation definitions; B: regression; C: classification; E: integration |
| Results | 3.5 | B: regression/demand intervals, 1.0; C: classification/price intervals, 1.0; D: drift/adaptation, 1.5; E: integration |
| Live-Week Forecast | 0.75 | D coordinates the team's own conclusions; E integrates |
| Discussion | 1.0 | E coordinates; everyone contributes limitations |
| Conclusion | 0.25 | E independently organises agreed conclusions; everyone reviews |

This is an internal page budget, not report prose. If the draft is too long, remove repeated background first; do not move all essential marking evidence into appendices. References and appendices are excluded from the main-text limit, and markers need not read appendices.

## 5. Schedule

Planned on 2026-11-08. The supplied specification states submission on November 22 at 18:00 and peer review on November 23 at 18:00. Check Moodle for the governing deadlines and updates; do not assume a deadline timezone that the team has not verified.

| Internal deadline | Task | Owner |
|---|---|---|
| Nov 09 | Confirm A–E, clone the repository, obtain/check the CSV, read the specification and relevant code, start the contribution log | Everyone |
| Nov 11 | Prepare evidence indexes and outstanding analysis questions; E establishes the report structure and collection checklist | A/B/C/D: technical material; E: coordination |
| Nov 12 | Optional practice package; D follows the course page if participating | D, with support from others |
| Nov 14 | Independently written section drafts, captions, initial references, and candidate live-week evidence | Everyone |
| Nov 16 | Finish cross-review and agree on live-week point predictions and intervals | Everyone; D chairs |
| Nov 18 | Integrate within 10 pages; freeze code/experiment changes; avoid last-minute major changes for speculative gains | E: integration; C: formatting review; D: engineering; everyone revises their own text |
| Nov 19 | Optional second practice run; final environment/zip checks and failure resolution | D; B/C review |
| Nov 20, noon | Consolidate course clarification questions early enough to seek help before forum support ends | E collects; D verifies technical questions and asks |
| Nov 21 | Final PDF, source zip, and model zip; check each item and obtain team approval | D: submission files; E: final report; C: independent review; everyone signs off |
| Nov 22, 12:00 internal target | Upload to Moodle early and retain confirmation; the supplied specification's deadline is 18:00 | D; E/C review |
| Nov 23, 12:00 internal target | Each person completes their own peer review; the supplied specification's deadline is 18:00 | Every member individually |

## 6. Merging and Final Sign-Off

Each PR must state what changed, why, how it was checked, and which evidence it affects, and nominate a reviewer. Documentation-only changes do not require retraining. Algorithm changes must record training periods, parameters, seeds, environment, and old/new results; do not silently overwrite the baseline. D coordinates merges affecting final models.

Before submission, everyone confirms:

- They can explain both targets and both baselines.
- The three-stage protocol avoids leakage, and all four metrics are reported.
- Monthly intervals use both required methods, and day-type analysis uses a fixed reference.
- Both detectors operate online; at least three strategies include a triggered strategy; retrainings do not exceed six per task and strategy.
- The live-week forecast includes numerical predictions and intervals.
- Figures, references, and report format comply with the requirements.
- The three submission files are separate and mutually consistent.
- Every member understands the whole project for the project-related final-exam question.
