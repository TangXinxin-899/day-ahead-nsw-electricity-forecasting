# 给 D 的分类交接

**正式默认：团队 HistGradientBoosting + 定期扩展。**独立候选：LightGBM + 分类误差触发三年滑动。候选开发／后期相对团队复跑 +0.184／+0.237 pp，配对整周范围均跨 0。

| 候选配置 | 实际值 |
|---|---|
| LightGBM | reg_alpha=0.5，reg_lambda=5.0，其余预测模型超参数见 `output/candidate_manifest.json`，种子 9417，两线程 |
| 特征 | 79 列，严格顺序见 manifest，复用团队 features |
| 决策 | 正类概率 ≥0.50 输出 1 |
| 训练范围 | 2023-11-01 至 2026-10-31 市场日，52,608 行 |
| 回测更新 | 28 日分类错误率，2014 P99，三年窗口，540 天冷却，每策略最多六次，日终报警次日生效 |
| 产物 | 本地审核目录 `verification/rebuilt.joblib`，也可用命令重建 |
| Python 与依赖 | 3.11.18；numpy 2.4.6、pandas 3.1.0、scipy 1.17.1、scikit-learn 1.9.1、LightGBM 4.7.0、joblib 1.6.0 |

在含官方 CSV 和 harness 的团队根目录：

```powershell
python C_classification/rebuild_candidate.py --output C_classification/output/C_classificationandidate.joblib
python C_classification/benchmark.py --artifact C_classification/output/C_classificationandidate.joblib --compare C_classification/output/benchmark_windows_fresh.json
```

调用 `predict_price_up(bundle, history, weather_next, features)`。bundle 由 joblib 加载，含 clf、columns、threshold、config。结果为 `nsw_price_up` 整数 Series，48 行、与 weather_next 同索引。接入时只需让分类分支按固定列顺序计算概率并回传该列，团队回归和两列输出接口照常工作。若采用候选，将同一分类配置和训练窗接入组合 train.py。运行时模型参数固定。

本次新重建候选 161,819 字节。在 Linux 容器 2 CPU、4 GB、无网络、只读挂载条件下，14 天共 672 个标签与本次 Windows 结果完全相同。最长加载 0.0534 秒、单日推理 0.0439 秒。查看 `output/benchmark_linux_fresh.json`。这些日期用于接口与环境检查，均在已发布数据中。

D 仍需用实际双任务包核对合计大小、训练脚本及官方 ZIP checker，确认报告和最终模型同版本。分类验收已提供源码、配置、证据和可重建候选。
