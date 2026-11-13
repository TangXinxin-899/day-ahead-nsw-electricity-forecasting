"""Recompute archived metrics and compare the independent acceptance run."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from run import official, sha256


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    parser.add_argument('fresh', type=Path)
    args = parser.parse_args()
    archive, fresh = args.archive, args.fresh
    compared = {}
    for name in ('model_comparison_2014', 'historical_monthly', 'historical_yearly',
                 'historical_overall', 'monthly_accuracy_ci', 'strategy_periods',
                 'strategy_monthly', 'strategy_yearly', 'strategy_monthly_accuracy_ci'):
        a = pd.read_csv(archive / f'{name}.csv')
        b = pd.read_csv(fresh / f'{name}.csv')
        volatile = ['fit_s', 'predict_s', 'sampled_process_peak_rss_mib', 'artifact_bytes']
        pd.testing.assert_frame_equal(a.drop(columns=volatile, errors='ignore'),
                                      b.drop(columns=volatile, errors='ignore'))
        compared[name] = len(a)
    for name in ('model_comparison_2014_predictions', 'historical_predictions', 'strategy_predictions'):
        a = pd.read_csv(archive / f'{name}.csv.gz')
        b = pd.read_csv(fresh / f'{name}.csv.gz')
        pd.testing.assert_frame_equal(a, b)
        compared[name] = len(a)
    for prefix in ('historical', 'strategy'):
        preds = pd.read_csv(fresh / f'{prefix}_predictions.csv.gz', parse_dates=['market_day'])
        assert len(preds) == 207456 and preds.market_day.nunique() == 4322
        for suffix, keys in [('monthly', preds.market_day.dt.strftime('%Y-%m')),
                             ('yearly', preds.market_day.dt.strftime('%Y'))]:
            table = pd.read_csv(fresh / f'{prefix}_{suffix}.csv', dtype={'period': str})
            groups = dict(tuple(preds.groupby(keys)))
            for row in table.itertuples():
                group = groups[row.period]
                y, p = group.actual.to_numpy(), group[row.model].to_numpy()
                np.testing.assert_allclose([row.Acc, row.BalAcc],
                                           [official.accuracy(y, p), official.balanced_accuracy(y, p)])
                assert row.n == len(y)
    dates = pd.read_csv(fresh / 'retraining_log.csv', parse_dates=[
        'effective_day', 'training_last_day', 'training_first_day', 'alarm_observed_day'])
    assert (dates.training_last_day + pd.Timedelta(days=1) == dates.effective_day).all()
    triggered = dates.loc[dates.alarm_observed_day.notna()]
    assert (triggered.alarm_observed_day + pd.Timedelta(days=1) == triggered.effective_day).all()
    assert triggered.replayed_alarm.astype('boolean').all()
    counts = dates.loc[dates.replacement > 0].groupby('strategy').size()
    assert (counts <= 6).all()
    for _, group in triggered.groupby('strategy'):
        assert (group.alarm_observed_day.diff().dropna().dt.days >= 540).all()
    for name in ('monthly_accuracy_ci', 'strategy_monthly_accuracy_ci'):
        ci = pd.read_csv(fresh / f'{name}.csv')
        assert (ci.bootstrap_draws >= 1000).all()
        for label in ('iid', 'day'):
            assert ci[f'{label}_low'].between(0, 100).all()
            assert ci[f'{label}_high'].between(0, 100).all()
            np.testing.assert_allclose(ci[f'{label}_high'] - ci[f'{label}_low'], ci[f'{label}_width'])
    original = json.loads((archive / 'manifest.json').read_text(encoding='utf-8'))
    for name, field in [('run.py', 'experiment_sha256'), ('shared_features.py', 'feature_sha256')]:
        assert sha256(Path(__file__).with_name(name)) == original[field]
    print(json.dumps({'matched_archive_rows': compared, 'retrain_counts': counts.to_dict(),
                      'official_monthly_yearly_metrics_recomputed': True,
                      'archived_training_source_hashes_match': True}, indent=2))


if __name__ == '__main__':
    main()
