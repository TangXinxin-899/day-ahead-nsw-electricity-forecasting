# Project materials and existing solution

This guide covers the course kit README, data README, solution README, report worksheet and all starter notebook explanation cells. Commands and identifiers are preserved.

## A. Original project kit

See the [original kit README](../../README_KIT.md) for the full English instructions. The kit supplies the fixed CSV, an exploratory notebook with both baselines, a blank Forecaster template, a complete seven-day average example, the submission checker, the grading harness and pinned dependencies. Moodle provides the formal specification.

### 1. Environment

Use a dedicated Python 3.11 environment and match library versions when saving and loading models. Activate the environment in each new terminal.

On macOS or Linux:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

On Windows, run `py -3.11 -m venv .venv`, then `.venv\Scripts\activate.bat` in Command Prompt or `.venv\Scripts\Activate.ps1` in PowerShell. If the PowerShell execution policy blocks activation, use Command Prompt or follow the kit's instructions for `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`.

Alternatively, run `conda create -n comp9417 python=3.11` and `conda activate comp9417`. In the active environment, install requirements and check the versions:

```bash
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -c "import sklearn, pandas, numpy; print(sklearn.__version__, pandas.__version__, numpy.__version__)"
```

The kit specifies `torch==2.15.0` for PyTorch users only. It describes CPU wheels for Windows and Linux without an NVIDIA GPU and directs Intel Mac users to CSE, Colab or another machine. These are the supplied requirements. The existing final model uses scikit-learn.

### 2–3. Timestamps and exploration

Timestamps mark half-hour ends in AEST (UTC+10) year round. Market day D runs from 00:30 on D to 00:00 on D+1. When forecasting D+1, the final history timestamp is 00:00 on D+1. Explore the data with `python -m notebook starter_notebook.ipynb`.

### 4. Build the package

Include `model.py`, `train.py` and `artifacts/` in `my_package`. Artifacts must total no more than 100 MB. Start from the blank template or the example package. The example illustrates packaging with a seven-day mean and has no fitted model parameters. Rebuild it with `python example_package/train.py data/nem_weather_halfhourly_2010_2026.csv`.

Share feature code between training and prediction. Initialise from saved files and limit feature construction to the required history to meet the 20-second prediction deadline. Use portable paths. PyTorch users should use a state dictionary and load it on CPU with `map_location` and `weights_only=True`.

### 5–6. Check and archive

```bash
python check_submission.py my_package
zip -r submission.zip my_package
python check_submission.py submission.zip
```

Place files at the ZIP root or inside a sole top-level directory. Finder and Windows compression also work. Name the archive `submission.zip` and run the checker on the actual archive to be uploaded.

The checker runs the last 14 complete days using the grading call, timing and output rules. Those days generally overlap with final training, so use the check to verify execution and format. A failed live day costs two marks, and two or more failed days yield zero live marks. Grading uses Linux with 4 GB RAM, two CPUs, no internet and writes restricted to `/tmp`. Use only the released CSV. Cite Open-Meteo (CC BY 4.0) for weather and AEMO for market data.

## B. Data README

The CSV has one row per half-hour from 2010-01-01 00:30 to 2026-11-01 00:00, covering market days 2010-01-01 to 2026-10-31. It is the only dataset allowed for training, tuning and feature engineering. Page 2 of the specification lists columns and units. From 2021-10-01, five-minute market values were averaged to half-hourly values. Extreme and negative prices are real. Hourly weather was linearly interpolated. Acknowledge AEMO's aggregated price and demand data and Open-Meteo's historical API.

See the [original data README](../../data/README.md).

## C. Existing solution

The repository keeps the original kit alongside executable code and empirical evidence. The group authors the report under the rules on page 10 of the specification.

The recorded ARM experiments and plots used the Python 3.12 conda environment `2026t3-arm` with versions in `results/metadata.json`. Final training and the official ZIP check used the course-aligned Python 3.11 environment `2026t3`. See the final manifest for the recorded versions.

### Reproduction

Run from the root of a complete kit with the released CSV:

```bash
conda activate 2026t3-arm
export OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2
python analysis/experiment.py
python analysis/supplement.py
python analysis/validation_detail.py
python analysis/tables.py
python analysis/plots.py
conda activate 2026t3
python analysis/package.py
python analysis/audit.py
python check_submission.py submission.zip
```

To rebuild only the final artifacts, run `python my_package/train.py data/nem_weather_halfhourly_2010_2026.csv`. Train on 2010–2013, choose on 2014 and refit the frozen models on 2010–2014. Simulate January 2015 through October 2026 with day-ahead inputs. Select adaptation strategies on 2015–2024 and reserve 2025–2026 for the later check. Configuration is fixed and the seed is 9417. Prediction reads supplied inputs and artifacts and runs without file writes or network access.

### Files

| Path | Purpose |
|---|---|
| `my_package/model.py` | Shared time-safe features and a stateless Forecaster |
| `my_package/train.py` | Reproduce final models independently of analysis scripts |
| `my_package/training_config.json` | Stage-one model choices and adaptation configuration |
| `my_package/artifacts/` | Fitted models and provenance manifest |
| `analysis/experiment.py` | Model selection, simulation, detection, intervals, clustering and importance |
| `analysis/supplement.py` | Ablation, sensitivity and descriptive statistics |
| `analysis/plots.py` | Labelled plots from computed tables |
| `analysis/audit.py` | Feature consistency, future-market isolation, day boundaries, outputs and budgets |
| `results/` | Tables, figures, environment records and check outputs |
| `REPORT_WORKSHEET.md` | Questions and evidence for the team to write from |
| `submission.zip` | Final model package |
| `code.zip` | Sources and results, with the CSV and report PDF excluded |

### Implemented modelling decisions

1. Ridge and logistic regression fit scaling on the training split. Trees learn nonlinear interactions between weather and lags. Demand regression learns the residual relative to the equal mean of yesterday's and last week's same-slot demand. Market observations from the target day are excluded.
2. Calendar features use interval starts in AEST, placing midnight in the preceding market day. Target-day reanalysis weather is allowed. The 1-, 2-, 7- and 14-day lags, seven-day same-slot means and prior-day means use completed days.
3. Transform price features with `arcsinh(price/100)` to preserve negative values and compress extremes. Observed prices and the label threshold keep their original scale. The probability threshold is 0.5. Sensitivity is evaluated only on 2014.
4. Compute four monthly metrics, normal intervals for independent half-hours, Hoeffding intervals for price accuracy and 1,000 whole-day bootstrap draws with a fixed seed. Equal day lengths make resampled daily means equivalent to averaging the concatenated half-hours for MAPE and accuracy.
5. Divide each daily curve by its own mean. Fit PCA retaining at least 95% of training variance and choose k-means from k=2 through 6 using the training silhouette score. Both are fitted on 2010–2013 and stay fixed. Realised day types are retrospective evidence.
6. Compute input drift from z-scores of daily NSW mean demand, Sydney temperature and solar radiation, and transformed daily mean price. Take the daily RMS and a 28-day rolling mean. Standardise against the corresponding calendar month in 2010–2013. Use the 2014 99th percentile as threshold.
7. Monitor the selected frozen demand model's daily MAPE with a 28-day mean. Use the 2014 99th percentile of that statistic as threshold. Keep the frozen monitor throughout deployment. Both detectors are available at day end.
8. Periodic replacements take effect on 1 January of 2016, 2018, 2020, 2022, 2024 and 2026. Expanding windows use all valid history and sliding windows use three years. Triggered sliding uses error alarms, a 540-day cooldown and at most six updates. An alarm at market close can update the following day's model. Refit preprocessing at each update.
9. Select by development-period MAPE and balanced accuracy independently for each task. The final fit uses all released history for the expanding or frozen choice and the last three years for a sliding choice. Final fitting is a separate step from the simulated replacement schedule.

### Limitations to discuss

The hyperparameter grid is small for computational reasons. Threshold sensitivity is diagnostic. Grouped importance permutes whole days on 2014 and keeps the demand anchor fixed. Correlation and unrealistic feature combinations limit causal interpretation.

Monthly intervals estimate expected performance in comparable conditions. The independent method ignores within-day dependence, and the day bootstrap leaves cross-day dependence unmodelled. Inputs, errors and cluster distances provide evidence of change but cannot individually establish conditional drift. Cooldown and exhausted budgets can prevent replacement after an alarm. Reanalysis weather and evaluation on a single live week limit deployment conclusions.

The historical weekly ranges guide the December 2026 forecast. Consider seasonality, the age of the fit, holidays and weather. Strategy selection used the development simulation, so report the later 2025–2026 check separately. The macOS checker confirms local operation. Linux resource compliance still requires platform verification, and scores and rankings remain uncertain.

See the [full solution README](../../README_SOLUTION.md).

## D. Report worksheet

The main report has a 10-page limit at 11 pt and 1.5 line spacing, excluding references and appendices. The worksheet supplies questions and evidence for authors.

| Section | Questions | Evidence |
|---|---|---|
| Introduction (0.5 pp) | Which decisions do the forecasts support? How is the price threshold set? What dates, columns and assumptions apply? | Metadata, data summary, specification |
| Data analysis (1.25 pp) | How do demand, extremes, negative prices and class proportions change? Why normalise and choose this k? What do the centroids and annual shares show? | Annual data summary, cluster selection, Figures 04 and 08 |
| Methods (2 pp) | Why linear models and boosted trees? How do the anchor, midnight and input availability work? What was tuned in 2014? What are both baselines? | Validation, validation baselines, selection, code and audit |
| Results (2.5 pp) | What wins on validation? How do frozen models degrade? Do adaptation gains persist later? What do ablation, importance and interval widths show? | Overall, yearly and monthly results, ablation, Figures 01–03 and 06–07 |
| Drift and adaptation (1.25 pp) | What are the reference, statistics, thresholds and alarm dates? Do alarms accompany error? Does triggered updating beat periodic updating? Is updating worthwhile? | Drift days, retraining log, strategy selection, Figure 05 |
| Live forecast (0.75 pp) | What MAPE and balanced accuracy do you expect on 7–13 December? What intervals and seasonal evidence support your estimates? | Both weekly analogues, final manifest, reserved period |
| Discussion (1.25 pp) | Do the metrics suit operational needs and class changes? Can the detectors establish concept drift? What would forecast weather change? What would you improve first? | Comparisons and limitations |
| Conclusion (0.5 pp) | What are the main measured findings and practical limits? | Team synthesis |

- Report all four metrics and both baselines on validation and historical comparisons.
- Plot both monthly intervals and explain expected performance and within-day dependence. A formal comparison requires an interval for the difference.
- Show representative daily curves and annual shares alongside clustering scores.
- Compare alarm and replacement dates. Record updates and training cutoffs by model, strategy and task. Updates stop when the budget runs out.
- Distinguish development and reserved periods. Combine importance with ablation and qualify causal interpretation.
- Number and cite figures in the text, include axis units, and identify the model and period in captions.
- Give numerical live predictions and justify the intervals. Empirical quantiles describe historical outcomes.
- Discuss the known reanalysis weather assumption and class changes from price spikes.
- Cite the kit, AEMO, Open-Meteo, and any course material, theory or official documentation actually used. Check primary sources for causal claims about events.
- Disclose AI assistance as required. Every member should be able to explain the code and results.
- Enter the actual members and zIDs and an alias of at most 20 letters, digits or hyphens. Check Moodle updates, upload the PDF and two ZIPs separately, and complete peer assessment.

See the [full worksheet](../../REPORT_WORKSHEET.md).

## E. Starter notebook explanation cells

| Cell | Explanation |
|---|---|
| 0 | Load the data, define days D and D+1, build both day-ahead targets, calculate annual baselines and demonstrate the protocol with a simple 2010–2013 model. Run in the kit root with the pinned environment. |
| 2 | Timestamps are interval ends. The market day includes 00:30 through 23:30 and the following midnight. `da.market_day` maps them. |
| 4 | The notebook associates falling midday demand with rooftop solar growth and observes that the evening peak fell less. It describes negative prices as rare before 2020. Verify specific causal claims independently. |
| 6 | Each row predicts demand and the price class for one half-hour of D+1. Example features use the same slot from D and D−6 and D+1 weather. Whole-day shifts prevent market leakage. The team designs stronger features. |
| 8 | Report both required baselines. They are difficult to beat. |
| 10 | Fit on 2010–2013, validate on 2014 and freeze for later years. Ridge illustrates the protocol. Use at least two distinct families per task and justify features. |
| 12 | The example demonstrates a complete package, the template is the starting interface, and `python check_submission.py your_package` uses the grading call. |

Read the [annotated notebook](annotated-code/starter_notebook.ipynb) or its [Python export](annotated-code/starter_notebook_export.py).
