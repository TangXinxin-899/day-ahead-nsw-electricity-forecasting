# Git 上传清单

目标：团队 checkout 根目录下的 C_classification。基线检查日期 2026-11-13，main df0a0b6 无此目录。提交前人工核对新版本与访问名单。

分类模型由重建命令生成，二进制和逐时明细保留在本地审核副本。以下聚合 CSV含衍生统计，PNG 含用于分析的历史片段，提交范围为课程允许的组内私有仓库。

| 建议上传路径 | 字节 | 用途 | 能否重新生成 | 原始数据／凭据／已知冲突 |
|---|---:|---|---|---|
| `.dockerignore` | 15 | Restrict Docker build inputs | 源文件 | 无 |
| `.gitignore` | 300 | Exclude generated or private local files | 源文件 | 无 |
| `CLASSIFICATION_FINAL_SUMMARY.md` | 3620 | Selection and contribution facts | 源文件 | 无 |
| `C_COMPLETION_CHECKLIST.md` | 3703 | Requirement-level acceptance | 源文件 | 无 |
| `Dockerfile` | 203 | Pinned Linux classification benchmark | 源文件 | 无 |
| `EVIDENCE_FOR_E.md` | 3326 | Evidence index and analysis questions | 源文件 | 无 |
| `HANDOFF_D.md` | 2274 | Candidate configuration and D integration | 源文件 | 无 |
| `MANUAL_GIT.md` | 4438 | Commands and PR text for human review | 源文件 | 无 |
| `README.md` | 7203 | Environment, reproduction and result index | 源文件 | 无 |
| `audit_results.py` | 3947 | Independently compare and score replay results | 源文件 | 无 |
| `benchmark.py` | 2793 | Prediction contract and cross-platform digest | 源文件 | 无 |
| `evidence.py` | 10542 | Compute supporting statistics and writing facts | 源文件 | 无 |
| `handoff.py` | 1056 | Classification prediction adapter | 源文件 | 无 |
| `history.py` | 19006 | Chronological forecasts, intervals, detectors and updates | 源文件 | 无 |
| `output/01_frozen_annual.png` | 141220 | Archived figure | 可，使用 README 的运行入口 | 无 |
| `output/02_monthly_accuracy_intervals.png` | 763061 | Archived figure | 可，使用 README 的运行入口 | 无 |
| `output/03_representative_day.png` | 88294 | Archived figure | 可，使用 README 的运行入口 | 无 |
| `output/04_class_balance_recall.png` | 179851 | Archived figure | 可，使用 README 的运行入口 | 无 |
| `output/05_adaptation.png` | 226075 | Archived figure | 可，使用 README 的运行入口 | 无 |
| `output/06_online_detectors.png` | 287846 | Archived figure | 可，使用 README 的运行入口 | 无 |
| `output/analysis_facts.md` | 4695 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/benchmark_linux_fresh.json` | 542 | Current acceptance evidence | 可，使用 README 的运行入口 | 无 |
| `output/benchmark_windows_fresh.json` | 510 | Current acceptance evidence | 可，使用 README 的运行入口 | 无 |
| `output/candidate_manifest.json` | 2647 | Locked configuration | 可，使用 README 的运行入口 | 无 |
| `output/candidate_vs_team.csv` | 401 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/detector_audit.json` | 481 | Locked configuration | 可，使用 README 的运行入口 | 无 |
| `output/historical_extreme_months.csv` | 5131 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/historical_monthly.csv` | 180648 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/historical_overall.csv` | 4352 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/historical_week_analogues.csv` | 13498 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/historical_week_summary.json` | 211 | Locked configuration | 可，使用 README 的运行入口 | 无 |
| `output/historical_yearly.csv` | 15612 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/locked_selection_2014.json` | 1320 | Locked configuration | 可，使用 README 的运行入口 | 无 |
| `output/manifest.json` | 3088 | Locked configuration | 可，使用 README 的运行入口 | 无 |
| `output/model_comparison_2014.csv` | 1270 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/monthly_accuracy_ci.csv` | 216456 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/optimization_before_after_2014.csv` | 1846 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/optimization_trials_2014.csv` | 11799 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/paired_week_gain_sensitivity.csv` | 180 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/previous_day_spike_diagnostics.csv` | 2567 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/reproduction_audit.json` | 769 | Current acceptance evidence | 可，使用 README 的运行入口 | 无 |
| `output/retraining_log.csv` | 4717 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/strategy_monthly.csv` | 186576 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/strategy_monthly_accuracy_ci.csv` | 223065 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/strategy_periods.csv` | 4453 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/strategy_yearly.csv` | 16049 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/tests_final.log` | 1069 | Current acceptance evidence | 可，使用 README 的运行入口 | 无 |
| `output/threshold_sweep_2014.csv` | 52109 | Aggregated classification evidence | 可，使用 README 的运行入口 | 无 |
| `output/validation_baseline_timing.csv` | 169 | Current acceptance evidence | 可，使用 README 的运行入口 | 无 |
| `plots.py` | 5667 | Generate the six evidence figures | 源文件 | 无 |
| `rebuild_candidate.py` | 2391 | Rebuild frozen delivery model from the CSV | 源文件 | 无 |
| `run.py` | 18407 | Official labels, training, validation, optimization | 源文件 | 无 |
| `shared_features.py` | 2180 | Standalone reference for team feature parity | 源文件 | 无 |
| `test_classification.py` | 5588 | Seven causality, interface and reproducibility checks | 源文件 | 无 |
| `GIT_UPLOAD_MANIFEST.md` | 自身计入总量 | 文件清单 | 可，由审核目录生成 | 无 |

## 保留本地并排除

| 原有或重跑文件 | 字节 | 理由／如何生成 |
|---|---:|---|
| `output/benchmark_linux.json` | 542 | 旧日志或冗余运行记录；本次验收证据已单列 |
| `output/benchmark_rebuild.json` | 510 | 旧日志或冗余运行记录；本次验收证据已单列 |
| `output/benchmark_windows.json` | 469 | 旧日志或冗余运行记录；本次验收证据已单列 |
| `output/candidate_rebuilt.joblib` | 161819 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/C_classificationandidate.joblib` | 161808 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/hist_2014_default.joblib` | 247220 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/hist_after_frozen.joblib` | 245207 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/hist_before_frozen.joblib` | 245205 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/historical_predictions.csv.gz` | 1591383 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/historical_resources.csv` | 402 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/label_mean_differences.csv` | 153 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/lightgbm_2014_default.joblib` | 162245 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/lightgbm_after_frozen.joblib` | 162333 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/lightgbm_before_frozen.joblib` | 161907 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/logistic_2014_default.joblib` | 3515 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/logistic_after_frozen.joblib` | 3042 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/logistic_before_frozen.joblib` | 3494 | 可重建模型；运行对应阶段或 rebuild_candidate.py |
| `output/model_comparison_2014_predictions.csv.gz` | 479938 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/online_detector_replay.csv` | 615933 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/representative_day.csv` | 4039 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/reproduction_2014.csv` | 1073 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/reproduction_2014_predictions.csv.gz` | 315177 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/strategy_predictions.csv.gz` | 1585718 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/validation_baseline_timing.csv` | 167 | 逐时或逐日明细、局部记录或可重跑的统计；使用 run.py all 和 evidence.py |
| `output/verification.log` | 26623 | 旧日志或冗余运行记录；本次验收证据已单列 |
| `HANDOFF.md` | 2535 | 旧交接，使用 HANDOFF_D |
| `data/`、课程 PDF、官方模板和 harness 副本 | 不纳入 | 课程输入由各成员使用官方版本 |
| `.official-env/`、`.deps/`、`.conda-pkgs/`、`__pycache__/`、临时文件 | 不纳入 | 重建环境或运行时生成 |
| `verification/` | 不纳入 | 全部验收中间文件在上一级本地目录 |
| 绝对路径、凭据、个人信息 | 不纳入 | 原 manifest 的 csv 字段替换为相对路径；内容扫描 |

人工核对：Private 标记、访问名单、所有暂存路径、模型／报告对应版本及课程允许的材料范围。
