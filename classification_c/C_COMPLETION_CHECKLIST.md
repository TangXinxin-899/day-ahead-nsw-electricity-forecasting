# C 分类验收

| Requirement | Evidence | Status | Issue | Action |
|---|---|---|---|---|
| 两个不同分类家族，第三模型，三个模型优化前后 | model_comparison_2014、optimization_before_after_2014、locked_selection_2014 | PASS | Logistic 与团队旧运行差 0.027 pp | 本次重训复现 C 归档，保留团队差异 |
| 两条基线，严格标签，市场日 | tests_final、validation_baseline_timing、官方 harness | PASS | 旧团队分组均值在 2017-05-14 产生一条标签差异 | C 已沿用官方逐日均值。原标签对照留在本地 |
| 历史输入、次日天气和日历、无市场信息泄漏 | tests_final、shared_features、run.py | PASS | 按月分批的无状态推理 | 单日对照和目标日市场值扰动通过 |
| 三段时间划分、开发期策略和后期检查 | manifest、locked_selection_2014、history.py、reproduction_audit | PASS | 后期属历史检查 | 保留此前锁定的 2014 配置，未新增搜索 |
| Accuracy、pooled BalAcc、类别比例和两类 Recall | historical_monthly/yearly、strategy_monthly/yearly、reproduction_audit | PASS | 单类 BalAcc 仅平均存在的类别 | 用官方函数重算月／年指标，自动测试核对单类 |
| 退化、实际标签与预测图、消融 | 图 01–04、historical_extreme_months、optimization_trials_2014 | PASS | 消融属于 2014 验证窗 | 查看 E 交接的统计边界 |
| 两种月度 95% Accuracy 区间 | monthly_accuracy_ci、strategy_monthly_accuracy_ci、reproduction_audit | PASS | 日间依赖未建模 | 重跑一致，每月整日抽样 ≥1,000 |
| 输入漂移、需求误差、分类误差检测 | detector_audit、图 06、history.py | PASS | 报警可能受类别或季节变化影响 | 需求误差六个日期复现；保留分类报警台账 |
| 冻结、定期扩展、定期滑动、两种触发 | strategy_periods、retraining_log、reproduction_audit | PASS | 小幅相对增益范围跨 0 | 核对每种最多六次、报警次日生效、训练末日早于生效 |
| 环境、种子、文件哈希、特征顺序 | manifest、locked_selection_2014、candidate_manifest | PASS | 原归档含主机绝对路径 | 待提交副本去除主机路径，保留哈希 |
| 重建时检查同名特征的计算值 | rebuild_candidate.py、tests_final | FIXED | 之前只核验名称及顺序 | 特征源码变化时逐值对照归档特征。新测试验证等价来源通过、扰动拒绝 |
| 预测整数类型与测试数据路径 | benchmark.py、test_classification.py、tests_final | FIXED | benchmark 未显式断言 dtype；测试仅接受默认数据布局 | 加整数断言及测试数据环境变量；7 项通过 |
| 分类候选重建、加载和 Linux 资源 | benchmark_windows_fresh、benchmark_linux_fresh、HANDOFF_D | PASS | 验证覆盖分类候选 | 新重建产物的 14 天标签与归档和 Linux 一致 |
| 团队双任务包的官方 checker | HANDOFF_D | PENDING | D 需使用最终组合 ZIP | D 集成后执行 |
| 最新仓库与提交路径 | 2026-11-13 主分支 df0a0b6，对比 3500216 | PASS | 私有仓库连接器 404，通过已登录浏览器核实 | 当前 main 无 classification_c；人工提交前刷新状态 |
| 私有访问仅限组员 | GitHub Private 标记 | PENDING | 完整访问人员名单未验收 | 用户在 GitHub Settings 核对 |
| 人工暂存、提交、推送与 PR | MANUAL_GIT.md | PENDING | 等待用户决定 | 用户按清单检查并执行 |

交接：D 用 HANDOFF_D；E 用 EVIDENCE_FOR_E 和 CLASSIFICATION_FINAL_SUMMARY。实验旧归档和本次重跑分别保存；修复不改标签、训练参数、预测指标或图表。测试与复现日志为本次生成。
