"""Contract and causality checks on the official CSV and small synthetic cases."""

import tempfile
import unittest
import os
from types import SimpleNamespace
from pathlib import Path

import numpy as np
import pandas as pd
from threadpoolctl import threadpool_limits

from handoff import predict_price_up
from history import accuracy_intervals, forecast, trigger_dates
from run import DEFAULT_DATA, defaults, fit, load_data, official, scores, shared_feature_function
from rebuild_candidate import verify_features
from run import HERE, sha256


class ClassificationContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.directory = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        data = Path(os.environ.get('CLASSIFICATION_C_DATA', str(DEFAULT_DATA)))
        cls.data, _ = load_data(data, Path(cls.directory.name))
        transform, _ = shared_feature_function()
        cls.transform = staticmethod(transform)

    @classmethod
    def tearDownClass(cls):
        cls.directory.cleanup()

    def test_strict_threshold_and_midnight(self):
        idx = pd.date_range('2010-01-01 00:30', periods=96, freq='30min')
        x = pd.DataFrame({'nsw_price': np.repeat([10., 10.], 48), 'nsw_demand': 1000}, index=idx)
        x.iloc[-1, 0] = 11.
        self.assertEqual(official.market_day(idx)[47], pd.Timestamp('2010-01-01'))
        self.assertEqual(official.market_day(idx)[95], pd.Timestamp('2010-01-02'))
        p = official.targets(x, '2010-01-02').nsw_price_up
        self.assertEqual(p.sum(), 1)
        self.assertEqual(p.iloc[-1], 1)

    def test_batched_labels_and_baselines_against_harness(self):
        data = self.data
        altered = pd.read_csv(Path(self.directory.name) / 'label_mean_differences.csv', index_col=0)
        dates = [pd.Timestamp(v) for v in ('2014-01-01', '2014-12-31', '2020-02-29', '2026-10-31')]
        dates.extend(official.market_day(pd.DatetimeIndex(altered.index)).unique())
        for day in dates:
            m = data.day == day
            hist, weather = official.make_inputs(data.frame, day)
            expected = official.targets(data.frame, day).nsw_price_up.to_numpy()
            np.testing.assert_array_equal(data.y[m], expected)
            for name, lag in [('yesterday', 1), ('last_week', 7)]:
                np.testing.assert_array_equal(data.baseline[name][m],
                                              official.baseline(hist, weather, lag).nsw_price_up)

    def test_future_market_changes_cannot_change_features(self):
        data = self.data
        day = pd.Timestamp('2014-01-01')
        mask = data.day == day
        hist, weather = official.make_inputs(data.frame, day)
        subset = pd.concat([hist.iloc[-28*48:], weather.reindex(columns=data.frame.columns)])
        observed = self.transform(subset).iloc[-48:]
        pd.testing.assert_frame_equal(observed, data.x.loc[mask])
        subset.loc[weather.index, official.MARKET_COLS] = -1e6
        pd.testing.assert_frame_equal(self.transform(subset).iloc[-48:], observed)

    def test_monthly_batch_matches_separate_market_days(self):
        data = self.data
        config = defaults('logistic')
        training = data.valid & (data.day >= '2013-11-01') & (data.day < '2014-01-01')
        mask = (data.day >= '2014-01-01') & (data.day < '2014-01-05')
        with threadpool_limits(2):
            model, cols, _ = fit(data, config, training)
            batch = forecast(data, model, cols, .5, mask)
            output = []
            for day in data.day[mask].unique():
                h, w = official.make_inputs(data.frame, day)
                p = predict_price_up({'clf': model, 'columns': cols, 'threshold': .5},
                                     h, w, self.transform)
                self.assertEqual(len(p), 48)
                self.assertTrue(p.index.equals(w.index))
                self.assertTrue(np.issubdtype(p.dtype, np.integer))
                self.assertTrue(p.isin([0, 1]).all())
                output.extend(p)
        np.testing.assert_array_equal(batch, output)

    def test_single_class_metric_and_day_bootstrap(self):
        y, p = np.array([1, 1]), np.array([0, 1])
        s = scores(y, p)
        self.assertEqual(s['BalAcc'], 50)
        self.assertTrue(np.isnan(s['recall_0']))
        days = np.array([[True]*48, [False]*48] * 10)
        result = accuracy_intervals(days, 1000, np.random.default_rng(0))
        self.assertEqual(result['Acc'], 50)
        self.assertGreater(result['day_width'], result['iid_width'])

    def test_trigger_next_day_cooldown_and_budget(self):
        days = pd.date_range('2015-01-01', periods=3500, freq='D')
        dates = trigger_dates(pd.DataFrame({'alarm': True}, index=days), 'alarm')
        self.assertEqual(len(dates), 6)
        self.assertEqual(dates[0], pd.Timestamp('2014-12-31') + pd.Timedelta(days=541))
        self.assertTrue(all((b-a).days >= 540 for a, b in zip(dates, dates[1:])))

    def test_rebuild_accepts_equivalent_source_and_rejects_changed_features(self):
        frame = self.data.frame.iloc[:48*20]
        transform, _ = shared_feature_function()
        data = SimpleNamespace(frame=frame, x=transform(frame))
        runtime = {'feature_sha256': 'different source file'}
        original = {'feature_sha256': sha256(HERE / 'shared_features.py')}
        verify_features(data, runtime, original)
        data.x.iloc[-1, 0] += 1
        with self.assertRaises(AssertionError):
            verify_features(data, runtime, original)


if __name__ == '__main__':
    unittest.main(verbosity=2)
