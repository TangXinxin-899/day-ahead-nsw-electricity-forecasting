"""Generate writing evidence and a contribution checklist from actual outputs."""

import argparse
from pathlib import Path
import time

import numpy as np
import pandas as pd

from run import DEFAULT_DATA, HERE, official, read_json, sha256


def table(columns, rows):
    def row(values):
        return '| ' + ' | '.join(str(value) for value in values) + ' |'
    return '\n'.join([row(columns), row(['---']*len(columns)), *(row(r) for r in rows)])


def num(value):
    return f'{value:.3f}'


def paired_week_sensitivity(predictions, candidate, output):
    """Descriptive paired resampling; both models see the same sampled weeks."""
    rng = np.random.default_rng(9417)
    rows = []
    for period, frame in [
        ('development_2015_2024', predictions.loc[predictions.market_day.dt.year <= 2024]),
        ('later_2025_2026', predictions.loc[predictions.market_day.dt.year >= 2025]),
    ]:
        y = frame.actual.to_numpy()
        p = frame[candidate].to_numpy()
        q = frame.team_hist_periodic_expanding.to_numpy()
        values = np.column_stack([
            y == 0, y == 1, (y == 0) & (p == 0), (y == 1) & (p == 1),
            (y == 0) & (q == 0), (y == 1) & (q == 1),
        ])
        n = len(values) // (7*48)
        weeks = values[:n*7*48].reshape(n, 7*48, 6).sum(axis=1)
        sums = weeks[rng.integers(0, n, (2000, n))].sum(axis=1)
        difference = (sums[:, 2:4]-sums[:, 4:6]) / sums[:, :2]
        lo, hi = np.percentile(difference.mean(axis=1) * 100, [2.5, 97.5])
        rows.append({'period': period, 'weeks': n, 'resamples': 2000,
                     'lower_pp': lo, 'upper_pp': hi})
    table = pd.DataFrame(rows)
    table.to_csv(output / 'paired_week_gain_sensitivity.csv', index=False)
    return table


def time_rule_baselines(path, output):
    data = official.load_dataset(path)
    days = pd.date_range('2014-01-01', '2014-12-31', freq='D')
    expected = pd.read_csv(output / 'reproduction_2014_predictions.csv.gz')
    rows = []
    for name, lag in [('yesterday', 1), ('last_week', 7)]:
        times, predictions = [], []
        for day in days:
            start = data.index.searchsorted(day + pd.Timedelta(minutes=30))
            history = data.iloc[start-7*48:start]
            weather = data.iloc[start:start+48][official.WEATHER_COLS]
            clock = time.perf_counter()
            p = official.baseline(history, weather, lag).nsw_price_up
            times.append(time.perf_counter() - clock)
            predictions.extend(p)
        np.testing.assert_array_equal(predictions, expected[name])
        rows.append({'model': name, 'n': len(predictions), 'fit_s': 0,
                     'predict_total_s': sum(times), 'max_predict_day_s': max(times)})
    pd.DataFrame(rows).to_csv(output / 'validation_baseline_timing.csv', index=False)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--output', type=Path, default=HERE / 'output')
    cli.add_argument('--data', type=Path, default=DEFAULT_DATA)
    args = cli.parse_args()
    out = args.output
    read = lambda filename: pd.read_csv(out / filename)
    manifest = read_json(out / 'manifest.json')
    if sha256(args.data) != manifest['csv_sha256']:
        raise ValueError('Baseline timing data does not match the experiment CSV.')
    time_rule_baselines(args.data, out)
    final = read_json(out / 'candidate_manifest.json')
    validation = read('optimization_before_after_2014.csv')
    history = read('historical_overall.csv')
    strategies = read('strategy_periods.csv')
    comparisons = read('candidate_vs_team.csv')
    log = read('retraining_log.csv')
    ci = read('monthly_accuracy_ci.csv')
    extremes = read('historical_extreme_months.csv')
    spikes = read('previous_day_spike_diagnostics.csv')
    detector = read_json(out / 'detector_audit.json')
    weeks = read_json(out / 'historical_week_summary.json')
    chosen = final['config']['family'] + '_after'
    counts = log.loc[log.replacement > 0].groupby('strategy').size()
    reference = read('reproduction_2014.csv')
    full = history.loc[history.period == 'all_2015_2026'].set_index('model')
    family_rows = []
    for family in ['logistic', 'hist', 'lightgbm']:
        for version in ['before', 'after']:
            entry = validation.loc[(validation.model == family) & (validation.version == version)].iloc[0]
            family_rows.append((family, version, num(entry.Acc), num(entry.BalAcc), num(entry.recall_0),
                                num(entry.recall_1), num(entry.gain_vs_yesterday_pp),
                                num(full.loc[f'{family}_{version}', 'BalAcc'])))
    strategy = strategies.pivot(index='model', columns='period', values='BalAcc')
    order = ['frozen', 'periodic_expanding', 'periodic_sliding', 'existing_triggered_sliding',
             'classification_triggered_sliding', 'team_hist_periodic_expanding', 'yesterday']
    strategy_rows = [
        (name, int(counts.get(name, 0)), *(num(strategy.loc[name, p]) for p in
         ['development_2015_2024', 'later_2025_2026', 'all_2015_2026']))
        for name in order if name in strategy.index
    ]
    block = ci.loc[ci.model == chosen]
    worst = extremes.loc[(extremes.model == chosen) & (extremes.reason == 'worst_BalAcc')].iloc[0]
    spike_rows = spikes.loc[spikes.model.isin([chosen, 'hist_before', 'yesterday'])]
    sample_day = read('representative_day.csv').market_day.iloc[0]
    vs_team = comparisons.set_index('period').gain_vs_team_pp
    sensitivity = paired_week_sensitivity(pd.read_csv(
        out / 'strategy_predictions.csv.gz', parse_dates=['market_day']), final['strategy'], out)
    lines = [
        '# C 分类实验事实与贡献记录素材',
        '',
        f'- CSV 有 {manifest["rows"]:,} 条记录，{manifest["first_timestamp"]} 至 '
        f'{manifest["last_timestamp"]}。特征 {len(manifest["features"])} 列。',
        f'- 实际环境 Python {manifest["python"]}。官方分类依赖版本和文件 SHA256 见 manifest.json。',
        f'- 对比目标环境的团队提交 {manifest["team_reference_commit"]}。'
        f'本次使用 {manifest["feature_source"]}。',
        f'- Logistic 与团队记录的 2014 BalAcc 差异 '
        f'{num(reference.set_index("model").loc["logistic", "delta_BalAcc_pp"])} 个百分点。'
        '仓库历史实验和本次运行环境不同。具体数值差异的原因未单独隔离。',
        f'- 官方逐日均值与分组均值的标签差异有 {manifest["label_differences_vs_groupby"]} 条。'
        '逐条证据见 label_mean_differences.csv。2014 验证、历史评估均采用官方口径。',
        '',
        '## 2014 选择与历史冻结对照',
        '',
        table(['模型', '版本', '2014 Acc %', '2014 BalAcc %', '召回 0 %', '召回 1 %',
               '对昨天提升 pp', '历史冻结 BalAcc %'], family_rows),
        '',
        '证据文件：optimization_before_after_2014.csv、historical_overall.csv、'
        'optimization_trials_2014.csv、threshold_sweep_2014.csv。',
        '',
        '## 分类适应',
        '',
        table(['策略', '重训次数', '开发期 BalAcc %', '后期 BalAcc %', '全期 BalAcc %'], strategy_rows),
        '',
        f'- 开发期选定候选为 {final["config"]["family"]} / {final["strategy"]}。',
        f'- 相对复跑团队 Hist 定期扩展的开发期差值为 {num(vs_team.loc["development_2015_2024"])} pp，'
        f'后期差值为 {num(vs_team.loc["later_2025_2026"])} pp。'
        '全期差值不能独立用于选型。',
        '- 以相同历史整周配对重采样的增益范围（探索性，百分点）：' + '，'.join(
            f'{r.period} [{num(r.lower_pp)}, {num(r.upper_pp)}]' for r in sensitivity.itertuples())
        + '。这项敏感性分析假设整周之间可交换，且未修正开发期选型。',
        f'- 原需求误差触发日程复现一致：{detector["exact_schedule_match"]}。'
        '各次重训数据截止日和报警见 retraining_log.csv。',
        f'- 后期历史周共 {weeks["n"]} 周，BalAcc 中位数 {num(weeks["median"])}%，'
        f'经验范围 {num(weeks["empirical_2_5"])}%–{num(weeks["empirical_97_5"])}%。'
        '多季节历史范围，不能当作未来周保证或已校准区间。',
        '',
        '## 图表与问题清单',
        '',
        '- 01_frozen_annual.png：三种优化后的冻结模型与昨天规则，2026 仅到 10 月。',
        f'- 02_monthly_accuracy_intervals.png：全部六个冻结版本；{chosen} 的月度区间宽度中位数为'
        f'独立法 {num(block.iid_width.median())} pp、整日 bootstrap {num(block.day_width.median())} pp。',
        f'- 03_representative_day.png：{sample_day} 的价格、前日均价及 48 个标签。',
        f'- 04_class_balance_recall.png：{chosen} 最弱月 {worst.period}，'
        f'BalAcc {num(worst.BalAcc)}%，两类召回分别 {num(worst.recall_0)}% 和 {num(worst.recall_1)}%。',
        '- 05_adaptation.png：各策略逐年 pooled BalAcc。',
        '- 06_online_detectors.png：日终报警统计与实际模型替换生效日。',
        '- 自行解释：短期验证增益为何可能无法延续？正类比例变化、价格尖峰与两类召回分别支持什么观察？',
        '- 自行核实：历史周的季节和模型年龄与 12 月 live week 是否匹配？跨日依赖如何限制区间解释？',
        '',
        '### 前一日最高价分组',
        '',
        table(['组别', '模型', '真实正类 %', 'Acc %', 'BalAcc %'],
              [(r.condition, r.model, num(r.positive_pct), num(r.Acc), num(r.BalAcc))
               for r in spike_rows.itertuples()]),
        '',
        '分组阈值由 2010–2013 年最高价分布确定。观察的是关联，尚未检验因果。',
        '',
        '## 个人贡献记录素材',
        '',
        '- 原有团队工作：公共特征、Logistic 与 Hist、基线、检测器设计和既有适应日程。',
        '- 本次独立分类工作：官方口径复核；三模型复跑和优化；LightGBM、'
        '四组消融与阈值扫描；六版本冻结回测；月度区间；分类误差触发比较；候选集成和接口校验。',
        '- 从 README.md 和实际运行记录提取本人使用与核验过的贡献。学生自行写报告正文及贡献说明。',
        '',
    ]
    (out / 'analysis_facts.md').write_text('\n'.join(lines), encoding='utf-8')


if __name__ == '__main__':
    main()
