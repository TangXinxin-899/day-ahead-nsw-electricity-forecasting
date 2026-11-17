# C 分类实验事实与贡献记录素材

- CSV 有 295,104 条记录，2010-01-01 00:30:00 至 2026-11-01 00:00:00。特征 79 列。
- 实际环境 Python 3.11.18。官方分类依赖版本和文件 SHA256 见 manifest.json。
- 对比目标环境的团队提交 35002161bb2660f8132b6d3ba45b154bdba984ff。本次使用 snapshot:35002161bb2660f8132b6d3ba45b154bdba984ff。
- Logistic 与团队记录的 2014 BalAcc 差异 0.027 个百分点。仓库历史实验和本次运行环境不同。具体数值差异的原因未单独隔离。
- 官方逐日均值与分组均值的标签差异有 1 条。逐条证据见 label_mean_differences.csv。2014 验证、历史评估均采用官方口径。

## 2014 选择与历史冻结对照

| 模型 | 版本 | 2014 Acc % | 2014 BalAcc % | 召回 0 % | 召回 1 % | 对昨天提升 pp | 历史冻结 BalAcc % |
| --- | --- | --- | --- | --- | --- | --- | --- |
| logistic | before | 78.750 | 78.809 | 76.647 | 80.972 | 4.823 | 69.833 |
| logistic | after | 78.938 | 78.975 | 77.647 | 80.303 | 4.989 | 71.739 |
| hist | before | 81.553 | 81.605 | 79.691 | 83.519 | 7.619 | 73.765 |
| hist | after | 81.621 | 81.609 | 82.035 | 81.183 | 7.623 | 72.382 |
| lightgbm | before | 81.364 | 81.429 | 79.080 | 83.777 | 7.443 | 72.963 |
| lightgbm | after | 81.644 | 81.689 | 80.047 | 83.331 | 7.703 | 72.990 |

证据文件：optimization_before_after_2014.csv、historical_overall.csv、optimization_trials_2014.csv、threshold_sweep_2014.csv。

## 分类适应

| 策略 | 重训次数 | 开发期 BalAcc % | 后期 BalAcc % | 全期 BalAcc % |
| --- | --- | --- | --- | --- |
| frozen | 0 | 72.731 | 74.320 | 72.990 |
| periodic_expanding | 6 | 76.899 | 81.226 | 77.658 |
| periodic_sliding | 6 | 75.953 | 81.996 | 77.025 |
| existing_triggered_sliding | 6 | 76.449 | 82.007 | 77.445 |
| classification_triggered_sliding | 6 | 77.099 | 81.294 | 77.847 |
| team_hist_periodic_expanding | 6 | 76.915 | 81.057 | 77.647 |
| yesterday | 0 | 72.668 | 76.975 | 73.420 |

- 开发期选定候选为 lightgbm / classification_triggered_sliding。
- 相对复跑团队 Hist 定期扩展的开发期差值为 0.184 pp，后期差值为 0.237 pp。全期差值不能独立用于选型。
- 以相同历史整周配对重采样的增益范围（探索性，百分点）：development_2015_2024 [-0.088, 0.449]，later_2025_2026 [-0.195, 0.680]。这项敏感性分析假设整周之间可交换，且未修正开发期选型。
- 原需求误差触发日程复现一致：True。各次重训数据截止日和报警见 retraining_log.csv。
- 后期历史周共 95 周，BalAcc 中位数 81.093%，经验范围 66.750%–93.307%。多季节历史范围，不能当作未来周保证或已校准区间。

## 图表与问题清单

- 01_frozen_annual.png：三种优化后的冻结模型与昨天规则，2026 仅到 10 月。
- 02_monthly_accuracy_intervals.png：全部六个冻结版本；lightgbm_after 的月度区间宽度中位数为独立法 4.447 pp、整日 bootstrap 10.009 pp。
- 03_representative_day.png：2023-03-21 的价格、前日均价及 48 个标签。
- 04_class_balance_recall.png：lightgbm_after 最弱月 2023-03，BalAcc 58.655%，两类召回分别 97.374% 和 19.935%。
- 05_adaptation.png：各策略逐年 pooled BalAcc。
- 06_online_detectors.png：日终报警统计与实际模型替换生效日。
- 自行解释：短期验证增益为何可能无法延续？正类比例变化、价格尖峰与两类召回分别支持什么观察？
- 自行核实：历史周的季节和模型年龄与 12 月 live week 是否匹配？跨日依赖如何限制区间解释？

### 前一日最高价分组

| 组别 | 模型 | 真实正类 % | Acc % | BalAcc % |
| --- | --- | --- | --- | --- |
| other | yesterday | 50.716 | 72.351 | 72.368 |
| other | hist_before | 50.716 | 76.099 | 76.158 |
| other | lightgbm_after | 50.716 | 75.612 | 75.688 |
| high | yesterday | 39.682 | 74.596 | 73.786 |
| high | hist_before | 39.682 | 75.543 | 71.024 |
| high | lightgbm_after | 39.682 | 74.901 | 70.044 |

分组阈值由 2010–2013 年最高价分布确定。观察的是关联，尚未检验因果。

## 个人贡献记录素材

- 原有团队工作：公共特征、Logistic 与 Hist、基线、检测器设计和既有适应日程。
- 本次独立分类工作：官方口径复核；三模型复跑和优化；LightGBM、四组消融与阈值扫描；六版本冻结回测；月度区间；分类误差触发比较；候选集成和接口校验。
- 从 README.md 和实际运行记录提取本人使用与核验过的贡献。学生自行写报告正文及贡献说明。
