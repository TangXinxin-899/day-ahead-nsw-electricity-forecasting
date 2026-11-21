# Day-Ahead Forecasting of NSW Electricity Demand and Price Direction

> This is a group assignment for **COMP9417 Machine Learning** (Term 3, 2026), completed by a team of five students. The task and marking criteria are in [specs/project_spec.pdf](specs/project_spec.pdf).

This repository holds our group's code, results and model submission for the project. For each day, the models forecast the next day's 48 half-hours of NSW electricity demand (regression) and whether the price will be above the previous day's mean (classification). The project also studies how these models degrade from 2015 to 2026, and when retraining helps.

## Approach

- **Models:** Ridge regression or logistic regression, compared with histogram gradient-boosted trees. The trees were selected for both tasks on 2014. Demand models predict the residual from an anchor that averages yesterday's and last week's demand.
- **Features:** 79 day-ahead features: calendar terms, the target day's weather, and lagged NSW, Victorian and Queensland demand and prices. They use only data available at the end of day D.
- **Protocol:** train on 2010–2013, select on 2014, then refit on 2010–2014 to give the frozen models. Simulate January 2015 to October 2026 day by day. Choose the strategy on 2015–2024, and keep 2025–2026 aside as a later check.
- **Adaptation:** frozen models, periodic expanding windows, periodic three-year sliding windows, and retraining triggered by drift alarms. Each uses at most six retrains per task.
- **Drift detectors:** an input detector based on a 28-day mean of seasonal z-scores, and an error detector based on 28-day mean demand MAPE. Both thresholds are the 2014 99th percentile.
- **Final package:** periodic expanding trees for both tasks, refitted on all released data to 31 October 2026.

## Key results

| Period | Model | Demand MAPE | Price balanced accuracy |
|---|---|--:|--:|
| 2014 validation | Gradient-boosted trees | 2.43% | 81.61% |
| 2014 validation | Same half-hour yesterday | 4.94% | 73.99% |
| 2015–Oct 2026 simulation | Periodic expanding (selected) | 3.41% | 77.68% |
| 2015–Oct 2026 simulation | Frozen trees | 4.06% | 73.77% |
| 2015–Oct 2026 simulation | Same half-hour yesterday | 6.15% | 73.42% |
| 2025–Oct 2026 check | Periodic expanding (selected) | 4.47% | 81.21% |

The source tables are [results/NUMERICAL_EVIDENCE.md](results/NUMERICAL_EVIDENCE.md), [results/overall_metrics.csv](results/overall_metrics.csv) and [results/development_reserved_summary.csv](results/development_reserved_summary.csv).

## Repository layout

| Path | Contents |
|---|---|
| [`my_package/`](my_package/) | Submitted model package: `model.py` (`Forecaster`), `train.py`, `training_config.json`, `artifacts/` |
| [`analysis/`](analysis/) | Experiments: selection, historical simulation, detectors, confidence intervals, day types, ablations, figures, retrain trade-off, in-reference error |
| [`results/`](results/) | Result tables, logs and figures `01`–`11` |
| [`report_figures/`](report_figures/) | Script and output for the report's Figure 2 |
| [`A/`](A/) | Member A: introduction, data analysis and day types (report draft and evidence index) |
| [`B/`](B/) | Member B: independent review of the demand-side evidence |
| [`C_classification/`](C_classification/) | Member C: classification experiments, tests and outputs |
| [`D_drift_adaptation_review/`](D_drift_adaptation_review/) | Member D: drift detection, adaptation and live-week forecast (report draft, scripts, tables) |
| [`docs/`](docs/) | Work allocation, task list, contribution log, and the English and Chinese learning packages |
| `harness/`, `check_submission.py`, `requirements.txt` | Course kit: marking harness, official checker and pinned library versions |
| `example_package/`, `template/`, `starter_notebook.ipynb`, [`README_KIT.md`](README_KIT.md) | Unchanged course kit samples |
| [`data/README.md`](data/README.md) | Data dictionary. The CSV itself is not in the repository. |

## Reproduce

Put the course file at `data/nem_weather_halfhourly_2010_2026.csv` (git ignores it). Then run from the repository root:

```bash
# Experiments and figures (Python 3.12 environment, versions in results/metadata.json)
python analysis/experiment.py
python analysis/supplement.py
python analysis/validation_detail.py
python analysis/tables.py
python analysis/plots.py
python analysis/retrain_tradeoff.py
python analysis/inreference_error.py

# Final model, package and checks (Python 3.11 with requirements.txt)
python analysis/package.py        # trains my_package and writes submission.zip
python analysis/audit.py
python check_submission.py submission.zip
```

[README_SOLUTION.md](README_SOLUTION.md) explains each step and the modelling decisions. To rebuild only the model, run `python my_package/train.py data/nem_weather_halfhourly_2010_2026.csv`. It takes about 20 seconds and reproduces `artifacts/models.pkl` exactly (seed 9417).

## Submission

The final build is the [v2026.11.21 release](https://github.com/TangXinxin-899/day-ahead-nsw-electricity-forecasting/releases/tag/v2026.11.21). It contains `submission.zip` (model package), `code.zip` (code and results behind the report) and `SUBMISSION_CHECKLIST.md`. The package passes `check_submission.py` on the last 14 released days. The report PDF is submitted separately on Moodle.

## Team

| Member | GitHub | Role |
|---|---|---|
| A | [lenovocarry](https://github.com/lenovocarry) | Data analysis and day types |
| B | [gfreya0420-del](https://github.com/gfreya0420-del) | Regression and demand evidence |
| C | [MairthSwift](https://github.com/MairthSwift) | Classification |
| D | [TangXinxin-899](https://github.com/TangXinxin-899) | Technical integration, drift and adaptation, final submission |
| E | [520zhoubinbin](https://github.com/520zhoubinbin) | Report integration |

See [CONTRIBUTING.md](CONTRIBUTING.md) for how we work: branches and pull requests, review, and AI tool use. The full work allocation is in [docs/五人完整分工.md](docs/五人完整分工.md), with an English version in [docs/english-learning-package/five-member-work-allocation.md](docs/english-learning-package/five-member-work-allocation.md).

## Data credits

Market data from the Australian Energy Market Operator (AEMO). Weather data from [Open-Meteo](https://open-meteo.com) (CC BY 4.0). The dataset and kit are provided by the COMP9417 course staff.
