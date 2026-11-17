# COMP9417 分类实验

实验目录可放在小组仓库根目录下，或和 `comp9417_project_kit` 并列放置。实验在 Windows 上使用 Python 3.11 和课程固定的分类库版本。模型最终集成由 D 执行。

## 运行

在项目根目录使用 Python 3.11。安装官方 requirements，并额外安装用于测量内存的 psutil。把课程 CSV 放入官方 `data/`，或传入 `--data` 的绝对路径。

```powershell
python -m pip install -r requirements.txt psutil
python C_classification/run.py reproduce
python C_classification/run.py new
python C_classification/run.py optimize
python C_classification/run.py history
python C_classification/run.py adapt --classification-trigger
python C_classification/run.py all --classification-trigger --output C_classification/output/recheck
python C_classification/test_classification.py
python C_classification/benchmark.py --artifact C_classification/output/recheck/C_classificationandidate.joblib
python C_classification/evidence.py --output C_classification/output/recheck
python C_classification/rebuild_candidate.py --output C_classification/output/C_classificationandidate.joblib
```

默认把结果写到实验目录内的 `output/`。保留发布证据时，为上面每个实验子命令加 `--output C_classification/output/recheck`。子命令均接受 `--data` 和 `--output`。分开运行 `history` 或 `adapt` 时，要先在同一输出目录完成 `optimize`。锁定配置验证 CSV、特征源码、实验脚本及运行版本。测试可用环境变量 `CLASSIFICATION_C_DATA` 指定 CSV。

## 数据、实现和时间顺序

- [小组主分支基线提交](https://github.com/TangXinxin-899/comp9417-group-project/commit/35002161bb2660f8132b6d3ba45b154bdba984ff)。从小组 checkout 运行时，直接调用 `my_package/model.py` 的公共特征。独立目录使用该提交中公共特征的等价副本。实验用课程 harness 的分日和评分，并按 `targets` 的前日 Series.mean 逐天计算标签阈值。
- Logistic 的初始配置和 Hist 的初始配置对应小组已选版本。LightGBM 默认指预测模型超参数默认值，同时固定种子、两线程和确定性的列式训练。[LightGBM 参数](https://lightgbm.readthedocs.io/en/stable/pythonapi/lightgbm.LGBMClassifier.html)。
- 调参先在完整特征组上研究有限的参数变化，再用最好的完整特征设置测试四个消融。每次拟合的概率用于九个阈值。分类以 2014 BalAcc 选择，平分时优先接近 0.5 的阈值，再看 Accuracy。无缩放 Logistic 的迭代上限提高，以便给它合理收敛机会。
- 冻结版本用 2010–2014 重训，在历史期逐市场日的固定信息集预测。推理把不发生替换的日子按月分批，模型状态和输入定义与单日一致。测试覆盖分批与单日推理等价。
- 策略使用 2015–2024 选择，2025–2026 年 10 月只用于后期检查。已知的公开结果不视为全新盲测。现有触发策略复用小组记录的生效日，同时独立复跑其输入检测和需求误差哨兵以校验日期。需求哨兵只用于复核团队的分类重训信号。新分类误差触发为附加候选。
- 置信区间使用 Accuracy。整日重采样保留日内相关性，未建模日间相依。BalAcc 从每个时期原始半小时预测计算，单类时期按官方规则计分。尖峰表按初始训练期每日最高价的 95% 分位定义条件，结果只作关联分析。
- 内存记录是以 25 ms 间隔采样的整个进程 RSS，含数据与解释器。用作运行开销对比。计时随主机和并行负载变化。

## 结果入口

| 任务 | 文件 |
|---|---|
| 输入与运行环境 | `manifest.json`、`label_mean_differences.csv` |
| 原模型复现、LightGBM 与双基线 | `reproduction_2014.csv`、`model_comparison_2014.csv` |
| 优化参数、阈值和消融 | `optimization_trials_2014.csv`、`threshold_sweep_2014.csv`、`optimization_before_after_2014.csv`、`locked_selection_2014.json` |
| 全历史预测与退化 | `historical_predictions.csv.gz`、`historical_monthly.csv`、`historical_yearly.csv`、`historical_overall.csv`、`historical_extreme_months.csv` |
| 月度区间与尖峰 | `monthly_accuracy_ci.csv`、`previous_day_spike_diagnostics.csv` |
| 适应策略与预算 | `strategy_periods.csv`、`strategy_yearly.csv`、`strategy_monthly.csv`、`strategy_monthly_accuracy_ci.csv`、`retraining_log.csv`、`detector_audit.json`、`online_detector_replay.csv` |
| 候选和小组原策略比较 | `candidate_vs_team.csv`、`historical_week_summary.json` |
| 模型与接口 | `C_classificationandidate.joblib`、`candidate_manifest.json`、`handoff.py` |

逐时预测、逐日报警、原始标签差异及 joblib 留在本地，按运行入口生成。待提交文件的准确范围见 `GIT_UPLOAD_MANIFEST.md`。

## 给 D 的集成接口

```python
import joblib
from handoff import predict_price_up

classification = joblib.load(artifact_dir / 'C_classificationandidate.joblib')
price_up = predict_price_up(classification, history, weather_next, features)
```

`features` 是团队原函数，`price_up` 是带正确索引的 48 个整数 0/1。模型文件记录精确列顺序、配置和阈值。可在现有 Forecaster 的初始化中加载分类候选，或在已有推理代码中用 `x.loc[:, columns]` 选取列、按 manifest 的阈值给出分类列。若需要采纳，D 要把同一配置及时间窗口加到团队 `train.py`，用官方 CSV 重建组合产物，再检查最终 ZIP 的资源、文件大小、两列输出和完整 checker。

## Linux 分类验证

镜像只装分类用固定版本，运行时可限制为 2 CPU、4 GB、无网络和只读输入。这个验证覆盖分类候选，最终两任务 ZIP 仍由团队运行官方检查。

```powershell
docker build -t comp9417-c-check C_classification
docker run --rm --network none --cpus 2 --memory 4g --read-only --tmpfs /tmp -v "${PWD}:/project:ro" comp9417-c-check python /project/C_classification/benchmark.py
```

## 个人贡献记录素材

| 来源 | 可记录事项 |
|---|---|
| 团队既有 | 公共特征、Logistic／Hist 原始实验、两类检测器、定期和触发策略、原分类提交配置 |
| C 本次复现 | 官方标签／双基线核对、原模型重训、指标差异、冻结结果和策略独立复跑 |
| C 新增实验 | LightGBM 模型、三模型优化及消融、分类概率阈值扫描、分类错误触发滑动、分类部署适配与验证 |
| 可追溯证据 | 以上 CSV、配置、图、训练产物和测试日志。按成员实际操作及使用 AI 辅助代码的情况填写贡献表 |

本目录提供技术证据和写作素材。课程报告正文由学生自行撰写。

人工审核版见 `CLASSIFICATION_FINAL_SUMMARY.md`、`HANDOFF_D.md`、`EVIDENCE_FOR_E.md` 和 `C_COMPLETION_CHECKLIST.md`。待提交包仅含列入 `GIT_UPLOAD_MANIFEST.md` 的文件。先运行 `all` 可再生成本地预测明细。已归档的选择来自记录的特征源码与运行环境，首次在团队 checkout 运行完整实验时应使用新输出目录。重建入口会对照归档特征的实际值验证同名特征列。
