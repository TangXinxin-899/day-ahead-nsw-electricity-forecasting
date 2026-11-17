# 给 E 的实验数据与分析提纲

| 内容 | 可引用的数据事实 | 文件 |
|---|---|---|
| 2014 模型与基线 | 17,520 个半小时。优化 LightGBM BalAcc 81.689%，原 Hist 81.605%，双基线 73.986% 和 74.282% | `output/model_comparison_2014.csv`、`output/optimization_before_after_2014.csv` |
| 阈值与消融 | Hist 阈值 .50→.55 的验证增益约 0.004 pp，冻结全历史下降约 1.383 pp。LightGBM 去 margin 的 2014 BalAcc 80.744% | `output/threshold_sweep_2014.csv`、`output/optimization_trials_2014.csv`、`output/historical_overall.csv` |
| 长期与类别 | 2023-03 优化冻结 LightGBM 最低 BalAcc 58.655%，两类召回 97.374%／19.935%。原冻结 Hist 最差月 2018-10，BalAcc 60.696%。优化 Logistic 最差月 2022-06，BalAcc 35.420% | `output/historical_extreme_months.csv`、`output/historical_monthly.csv`、`output/historical_yearly.csv` |
| 前日尖峰关联 | 初始训练期定义前日最高价阈值 115.41。超过阈值组正类 39.68%，其余 50.72%。尖峰组 LightGBM Accuracy 74.90% 略高于昨天基线 74.60%，BalAcc 70.04% 低于 73.79% | `output/previous_day_spike_diagnostics.csv` |
| 月度不确定性 | 优化冻结 LightGBM 的区间宽度中位数 4.447 pp（半小时独立）、10.009 pp（整日 bootstrap，1,000 次） | `output/monthly_accuracy_ci.csv`、`output/strategy_monthly_accuracy_ci.csv` |
| 适应与预算 | 每种非冻结策略六次；原报警日期重现；开发期分类报警领先，后期需求报警领先。两段配对增益范围均跨 0 | `output/strategy_periods.csv`、`output/retraining_log.csv`、`output/detector_audit.json`、`output/paired_week_gain_sensitivity.csv` |
| Live-week 依据 | 候选在 95 个历史周的 BalAcc 中位数 81.093%，经验分位 66.750%–93.307% | `output/historical_week_analogues.csv`、`output/historical_week_summary.json` |

图号为 C 材料内部编号。正文编号由 E 统一。

| 图 | 图注事实 |
|---|---|
| `output/01_frozen_annual.png` | 三种优化冻结模型与昨天基线，逐年 pooled BalAcc，2026 截至 10 月 |
| `output/02_monthly_accuracy_intervals.png` | 六种冻结版本，月度 Accuracy，两种 95% 区间 |
| `output/03_representative_day.png` | 2023-03-21 的实际价格、前日均价及真实／预测 0/1；该月是优化冻结 LightGBM 最低 BalAcc 月 |
| `output/04_class_balance_recall.png` | 月度正类比例、两类召回 |
| `output/05_adaptation.png` | 各策略按年 pooled BalAcc |
| `output/06_online_detectors.png` | 报警统计、阈值、重训生效日 |

写作检查问题：

- 日内误差相关如何影响独立区间？整日 bootstrap 保留日内相关，但仍假设日块可交换。配对周重采样仅作敏感性分析，保留周内相关，未修正策略选择或周间依赖。
- 哪些误差变化来自类别比例，哪些同时体现少数类召回下降？前日尖峰是分组条件，尚不能作因果结论。报警也不能单独证明概念漂移。
- 正式方案仍若采用 Hist，live-week 估计使用团队 Hist 的对应历史证据。上表 LightGBM 的 95 周来自多个季节；结合 12 月和训练年龄再判断区间。
- 月度区间用 Accuracy。年度和全期 BalAcc 重新对半小时预测汇总；引用时保持版本、时段和指标对应。
