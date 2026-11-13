"""Chronological COMP9417 classification experiments. Run with --help."""

import argparse
from dataclasses import dataclass
import hashlib
import importlib
import importlib.util
import json
from pathlib import Path
import platform
import sys
import threading
import time

HERE = Path(__file__).resolve().parent
TEAM = HERE.parent
KIT = TEAM if (TEAM / 'harness/dayahead.py').is_file() else TEAM / 'comp9417_project_kit'
if (HERE / '.deps').is_dir():
    sys.path.append(str(HERE / '.deps'))
sys.path.insert(0, str(KIT / 'harness'))

import joblib
import numpy as np
import pandas as pd
import sklearn
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.utils.class_weight import compute_sample_weight
from threadpoolctl import threadpool_limits

import dayahead as official
from shared_features import features as snapshot_features

SEED = 9417
COMMIT = '35002161bb2660f8132b6d3ba45b154bdba984ff'
DATA_FILE = 'nem_weather_halfhourly_2010_2026.csv'
DEFAULT_DATA = KIT / 'data' / DATA_FILE
TEAM_RETRAIN = ['2017-01-03', '2018-10-02', '2020-06-09', '2021-12-01',
                '2023-05-25', '2024-11-15']
PERIODIC = [f'{year}-01-01' for year in range(2016, 2027, 2)]
FAMILIES = ('logistic', 'hist', 'lightgbm')
GROUPS = {
    'full': (),
    'without_weather': ('syd', 'mel', 'bne'),
    'without_neighbour': ('qld_', 'vic_'),
    'without_calendar': ('slot_', 'year_', 'weekday_', 'weekend_'),
    'without_margin': ('price_margin',),
}
THRESHOLDS = (.35, .40, .45, .475, .50, .525, .55, .60, .65)
REFERENCES = {
    'yesterday': (73.90410958904117, 73.98617484807123),
    'last_week': (74.24657534246575, 74.2817557319315),
    'logistic': (78.72146118721462, 78.78203174435667),
    'hist': (81.55251141552512, 81.60516891087958),
}


def shared_feature_function():
    path = TEAM / 'my_package/model.py'
    if not path.is_file():
        return snapshot_features, 'snapshot:' + COMMIT
    spec = importlib.util.spec_from_file_location('team_forecaster', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.features, str(path)


def sha256(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def official_arrays(frame, days):
    """Evaluate the official Series.mean for each complete previous market day."""
    price = frame.nsw_price.to_numpy()
    daily_mean = np.array([frame.nsw_price.iloc[i:i+48].mean()
                           for i in range(0, len(frame), 48)])
    previous = np.repeat(np.r_[np.nan, daily_mean[:-1]], 48)
    grouped_previous = pd.Series(days - pd.Timedelta(days=1)).map(
        frame.nsw_price.groupby(days).mean()).to_numpy()
    actual = (price > previous).astype(np.int8)
    grouped_label = (price > grouped_previous).astype(np.int8)
    differences = pd.DataFrame({
        'actual_price': price, 'official_previous_mean': previous,
        'groupby_previous_mean': grouped_previous,
        'official_label': actual, 'groupby_label': grouped_label,
    }, index=frame.index).loc[actual != grouped_label]
    baselines = {name: (frame.nsw_price.shift(48 * lag).to_numpy() > previous).astype(np.int8)
                 for name, lag in [('yesterday', 1), ('last_week', 7)]}
    return actual, baselines, previous, differences


@dataclass
class Dataset:
    frame: pd.DataFrame
    x: pd.DataFrame
    day: pd.DatetimeIndex
    y: np.ndarray
    baseline: dict
    previous_mean: np.ndarray
    valid: np.ndarray

    def through(self, end):
        return self.valid & (self.day < pd.Timestamp(end))


def load_data(path, out):
    frame = official.load_dataset(path)
    days = official.market_day(frame.index)
    if (frame.empty or frame.isna().any().any() or not frame.index.is_unique
            or frame.index.tz is not None
            or not (frame.index[1:] - frame.index[:-1] == pd.Timedelta(minutes=30)).all()
            or len(frame) % 48 or not (pd.Series(days).groupby(days).size() == 48).all()):
        raise ValueError('Expected the complete, regular, timezone-naive AEST course CSV.')
    transform, source = shared_feature_function()
    x = transform(frame)
    y, baseline, previous, differences = official_arrays(frame, days)
    valid = np.isfinite(x.to_numpy()).all(axis=1) & np.isfinite(previous)
    differences.to_csv(out / 'label_mean_differences.csv')
    runtime = {m: importlib.import_module(m).__version__ for m in
               ('numpy', 'pandas', 'scipy', 'sklearn', 'joblib')}
    try:
        runtime['lightgbm'] = importlib.import_module('lightgbm').__version__
    except ImportError:
        runtime['lightgbm'] = None
    manifest = {
        'csv': str(path.resolve()), 'csv_sha256': sha256(path), 'rows': len(frame),
        'columns': frame.columns.tolist(), 'features': x.columns.tolist(),
        'first_timestamp': str(frame.index[0]), 'last_timestamp': str(frame.index[-1]),
        'team_reference_commit': COMMIT, 'feature_source': source,
        'feature_sha256': sha256(TEAM / 'my_package/model.py' if source.startswith(str(TEAM))
                                else HERE / 'shared_features.py'),
        'experiment_sha256': sha256(__file__),
        'label_differences_vs_groupby': len(differences), 'seed': SEED,
        'python': platform.python_version(), 'platform': platform.platform(), 'versions': runtime,
        'stage1_training': '2010–2013', 'stage1_validation': '2014',
        'strategy_selection': '2015–2024', 'later_check': '2025–2026-10',
    }
    write_json(out / 'manifest.json', manifest)
    return Dataset(frame, x, days, y, baseline, previous, valid), manifest


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def settings(family, params=None, group='full', threshold=.5):
    return {'family': family, 'params': params or {}, 'group': group, 'threshold': threshold}


def defaults(family):
    if family == 'logistic':
        return settings(family, {'C': 1., 'scale': True, 'max_iter': 400})
    if family == 'hist':
        return settings(family, {'learning_rate': .08, 'max_iter': 120, 'max_leaf_nodes': 31,
                                 'min_samples_leaf': 20, 'l2_regularization': 10.})
    return settings(family)


def classifier(config):
    family = config['family']
    params = dict(config['params'])
    if family == 'logistic':
        scale = params.pop('scale')
        est = LogisticRegression(random_state=SEED, **params)
        return make_pipeline(StandardScaler(), est) if scale else est
    if family == 'hist':
        return HistGradientBoostingClassifier(random_state=SEED, early_stopping=False, **params)
    from lightgbm import LGBMClassifier
    return LGBMClassifier(random_state=SEED, n_jobs=2, verbosity=-1,
                          deterministic=True, force_col_wise=True, **params)


def columns(x, config):
    return [c for c in x.columns if not c.startswith(GROUPS[config['group']])]


def fit(data, config, mask):
    model = classifier(config)
    cols = columns(data.x, config)
    x, y = data.x.loc[mask, cols], data.y[mask]
    options = {}
    if config['family'] == 'lightgbm' and config['params'].get('scale_pos_weight') == 'balanced':
        # Balanced sample weights are recomputed only from this fit's labels.
        params = {k: v for k, v in config['params'].items() if k != 'scale_pos_weight'}
        model = classifier(dict(config, params=params))
        options['sample_weight'] = compute_sample_weight('balanced', y)
    start = time.perf_counter()
    model.fit(x, y, **options)
    return model, cols, time.perf_counter() - start


def predict_probability(model, x, cols):
    pos = np.flatnonzero(model.classes_ == 1)
    if len(pos) != 1:
        raise ValueError('Training must include the positive class.')
    # The recorded LightGBM build has named input features. Supply the same frame at inference.
    return model.predict_proba(x.loc[:, cols])[:, pos[0]]


def scores(y, p):
    return {
        'Acc': official.accuracy(y, p),
        'BalAcc': official.balanced_accuracy(y, p),
        'recall_0': float(np.mean(p[y == 0] == 0) * 100) if np.any(y == 0) else np.nan,
        'recall_1': float(np.mean(p[y == 1] == 1) * 100) if np.any(y == 1) else np.nan,
        'positive_pct': float(np.mean(y == 1) * 100),
        'predicted_positive_pct': float(np.mean(p == 1) * 100),
        'n': len(y), 'n0': int(np.sum(y == 0)), 'n1': int(np.sum(y == 1)),
    }


def assess(data, config, train, mask):
    done = threading.Event()
    rss = []
    try:
        import psutil
        process = psutil.Process()
        rss.append(process.memory_info().rss)
    except ImportError:
        process = None

    def sample():
        while not done.wait(.025):
            rss.append(process.memory_info().rss)

    sampler = threading.Thread(target=sample, daemon=True) if process else None
    if sampler:
        sampler.start()
    try:
        model, cols, fit_s = fit(data, config, train)
        start = time.perf_counter()
        p = predict_probability(model, data.x.loc[mask], cols)
        predict_s = time.perf_counter() - start
    finally:
        done.set()
        if sampler:
            sampler.join()
            rss.append(process.memory_info().rss)
    return model, cols, p, fit_s, predict_s, max(rss) / 2**20 if rss else None


def bundle(model, cols, config):
    return {'clf': model, 'columns': cols, 'threshold': config['threshold'], 'config': config}


def validate(data, out, families, stage):
    train = data.through('2014-01-01')
    val = data.valid & (data.day.year == 2014)
    y = data.y[val]
    rows = []
    preds = pd.DataFrame({'actual': y}, index=data.x.index[val])
    for name, labels in data.baseline.items():
        rows.append({'model': name, **scores(y, labels[val]), 'fit_s': 0., 'predict_s': 0.})
        preds[name] = labels[val]
    for family in families:
        cfg = defaults(family)
        model, cols, prob, fit_s, pred_s, rss = assess(data, cfg, train, val)
        p = (prob >= .5).astype(np.int8)
        rows.append({'model': family, **scores(y, p), 'fit_s': fit_s, 'predict_s': pred_s,
                     'sampled_process_peak_rss_mib': rss})
        preds[family] = p
        preds[family + '_probability'] = prob
        artifact = out / f'{family}_2014_default.joblib'
        joblib.dump(bundle(model, cols, cfg), artifact, compress=3)
        loaded = joblib.load(artifact)
        sample = data.x.loc[val].iloc[:48]
        if not np.array_equal(predict_probability(loaded['clf'], sample, loaded['columns']), prob[:48]):
            if not np.allclose(predict_probability(loaded['clf'], sample, loaded['columns']), prob[:48],
                               rtol=0, atol=1e-12):
                raise AssertionError(f'{family} save/load probability mismatch.')
        rows[-1]['artifact_bytes'] = artifact.stat().st_size
        print(f'2014 {family}: BalAcc={rows[-1]["BalAcc"]:.4f} fit={fit_s:.2f}s', flush=True)
    result = pd.DataFrame(rows)
    for i, row in result.iterrows():
        if row.model in REFERENCES:
            acc, ba = REFERENCES[row.model]
            result.loc[i, ['team_Acc', 'team_BalAcc', 'delta_Acc_pp', 'delta_BalAcc_pp']] = (
                acc, ba, row.Acc - acc, row.BalAcc - ba)
    result.to_csv(out / f'{stage}_2014.csv', index=False)
    preds.to_csv(out / f'{stage}_2014_predictions.csv.gz', compression='gzip')
    return result


def param_candidates(family):
    base = defaults(family)
    variations = {
        'logistic': [
            ('C_0.01', {'C': .01}), ('C_0.1', {'C': .1}), ('C_10', {'C': 10.}),
            ('no_scaling', {'scale': False, 'max_iter': 1200}),
            ('balanced_weights', {'class_weight': 'balanced'}),
        ],
        'hist': [
            ('shallow', {'max_leaf_nodes': 15}), ('more_leaves', {'max_leaf_nodes': 63}),
            ('lower_rate_more_trees', {'learning_rate': .04, 'max_iter': 240}),
            ('higher_rate_fewer_trees', {'learning_rate': .12, 'max_iter': 85}),
            ('larger_leaf', {'min_samples_leaf': 60}),
            ('lower_l2', {'l2_regularization': 1.}),
            ('higher_l2', {'l2_regularization': 30.}),
        ],
        'lightgbm': [
            ('shallow', {'num_leaves': 15}), ('more_leaves', {'num_leaves': 63}),
            ('lower_rate_more_trees', {'learning_rate': .045, 'n_estimators': 230}),
            ('higher_rate_fewer_trees', {'learning_rate': .15, 'n_estimators': 70}),
            ('larger_leaf', {'min_child_samples': 70}),
            ('regularized', {'reg_alpha': .5, 'reg_lambda': 5.}),
            ('balanced_weights', {'scale_pos_weight': 'balanced'}),
        ],
    }
    yield 'original_or_default', base
    for name, params in variations[family]:
        yield name, dict(base, params=base['params'] | params)


def select_rank(row):
    return (row['BalAcc'], -abs(row['threshold'] - .5), row['Acc'])


def optimize(data, out, manifest):
    train = data.through('2014-01-01')
    val = data.valid & (data.day.year == 2014)
    y = data.y[val]
    base_ba = scores(y, data.baseline['yesterday'][val])['BalAcc']
    trials, threshold_rows, comparisons = [], [], []
    chosen = {}
    for family in FAMILIES:
        records = []

        def evaluate(name, cfg):
            model, cols, p, fit_s, pred_s, rss = assess(data, cfg, train, val)
            del model
            rows = []
            for t in THRESHOLDS:
                row = {'model': family, 'trial': name, 'threshold': t, **scores(y, (p >= t).astype(np.int8))}
                row['gain_vs_yesterday_pp'] = row['BalAcc'] - base_ba
                rows.append(row)
            threshold_rows.extend(rows)
            best = max(rows, key=select_rank)
            fixed = next(r for r in rows if r['threshold'] == .5)
            record = {**best, 'BalAcc_at_0_5': fixed['BalAcc'], 'Acc_at_0_5': fixed['Acc'],
                      'feature_group': cfg['group'], 'features': len(cols),
                      'fit_s': fit_s, 'predict_s': pred_s,
                      'sampled_process_peak_rss_mib': rss,
                      'parameters': json.dumps(cfg['params'], sort_keys=True)}
            trials.append(record)
            records.append((record, dict(cfg, threshold=best['threshold'])))
            print(f'{family}/{name}: {record["BalAcc"]:.4f} ({fit_s:.2f}s)', flush=True)
            return fixed

        for name, cfg in param_candidates(family):
            fixed = evaluate(name, cfg)
            if name == 'original_or_default':
                comparisons.append(dict(fixed, version='before'))
        _, strongest = max(records, key=lambda item: select_rank(item[0]))
        for group in GROUPS:
            if group != 'full':
                evaluate(group, dict(strongest, group=group))
        best_row, best_cfg = max(records, key=lambda item: select_rank(item[0]))
        chosen[family] = best_cfg
        comparisons.append(dict(best_row, version='after'))
        pd.DataFrame(trials).to_csv(out / 'optimization_trials_2014.csv', index=False)
        pd.DataFrame(threshold_rows).to_csv(out / 'threshold_sweep_2014.csv', index=False)
    comparison = pd.DataFrame(comparisons)
    comparison.to_csv(out / 'optimization_before_after_2014.csv', index=False)
    selected = max((r for r in comparisons if r['version'] == 'after'), key=select_rank)['model']
    selection = {'provenance': selection_provenance(manifest), 'models': chosen,
                 'selected_family': selected, 'selection_rule': '2014 BalAcc, closest threshold to 0.5, then Acc'}
    write_json(out / 'locked_selection_2014.json', selection)
    return selection


def selection_provenance(manifest):
    return {k: manifest[k] for k in
            ('csv_sha256', 'feature_sha256', 'experiment_sha256', 'python', 'versions')}


def locked_selection(out, manifest):
    path = out / 'locked_selection_2014.json'
    if not path.exists():
        raise SystemExit('Run optimize in the same --output directory first.')
    selection = read_json(path)
    if selection['provenance'] != selection_provenance(manifest):
        raise SystemExit('Data, feature code, experiment code or runtime changed. Rerun optimize.')
    return selection


def cli():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['reproduce', 'new', 'optimize', 'history', 'adapt', 'all'])
    parser.add_argument('--data', type=Path, default=DEFAULT_DATA)
    parser.add_argument('--output', type=Path, default=HERE / 'output')
    parser.add_argument('--classification-trigger', action='store_true',
                        help='Add an optional classification-error-triggered candidate.')
    parser.add_argument('--bootstrap', type=int, default=1000)
    args = parser.parse_args()
    if args.bootstrap < 1000:
        parser.error('At least 1,000 daily bootstrap draws are required.')
    args.output.mkdir(parents=True, exist_ok=True)
    start = time.perf_counter()
    with threadpool_limits(limits=2):
        data, manifest = load_data(args.data, args.output)
        if args.stage in ('reproduce', 'all'):
            validate(data, args.output, ('logistic', 'hist'), 'reproduction')
        if args.stage in ('new', 'all'):
            validate(data, args.output, FAMILIES, 'model_comparison')
        if args.stage in ('optimize', 'all'):
            selection = optimize(data, args.output, manifest)
        if args.stage in ('history', 'adapt'):
            selection = locked_selection(args.output, manifest)
        if args.stage in ('history', 'adapt', 'all'):
            from history import run_history, run_adaptation
            if args.stage in ('history', 'all'):
                run_history(data, selection, args.output, args.bootstrap)
            if args.stage in ('adapt', 'all'):
                run_adaptation(data, selection, args.output, args.classification_trigger)
    print(f'Completed {args.stage} in {time.perf_counter() - start:.1f}s: {args.output}', flush=True)


if __name__ == '__main__':
    # Keep a single module instance when history imports the shared experiment functions.
    sys.modules['run'] = sys.modules[__name__]
    cli()
