"""Historical classification metrics, confidence intervals and adaptation."""

from pathlib import Path
import time

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor

from run import (FAMILIES, PERIODIC, SEED, TEAM_RETRAIN, bundle, defaults, fit,
                 predict_probability, scores, write_json)


def history_mask(data):
    return data.valid & (data.day >= '2015-01-01') & (data.day < '2026-11-01')


def forecast(data, model, cols, threshold, mask):
    """Batch stateless forecasts by calendar month, in chronological order.

    Features for each row have the same past-only values as a one-day call.
    No model replacement or statistic update occurs within a batch.
    """
    x = data.x.loc[mask, cols]
    if x.empty:
        return np.array([], dtype=np.int8)
    months = data.day[mask].to_period('M')
    boundaries = np.r_[0, np.flatnonzero(months[1:] != months[:-1]) + 1, len(months)]
    return np.concatenate([
        (predict_probability(model, x.iloc[a:b], cols) >= threshold).astype(np.int8)
        for a, b in zip(boundaries[:-1], boundaries[1:])
    ])


def prediction_frame(data, mask):
    d = data.day[mask]
    maxima = data.frame.nsw_price.groupby(data.day).max()
    prev_max = pd.Series(d - pd.Timedelta(days=1)).map(maxima).to_numpy()
    return pd.DataFrame({
        'market_day': d, 'actual': data.y[mask], 'actual_price': data.frame.nsw_price[mask],
        'previous_mean_price': data.previous_mean[mask], 'previous_max_price': prev_max,
        **{name: pred[mask] for name, pred in data.baseline.items()},
    }, index=data.frame.index[mask])


def period_tables(frame, models, period):
    dates = pd.DatetimeIndex(frame.market_day)
    if period == 'month':
        groups = frame.groupby(dates.to_period('M'))
    elif period == 'year':
        groups = frame.groupby(dates.year)
    else:
        groups = [
            ('all_2015_2026', frame),
            ('development_2015_2024', frame.loc[dates.year <= 2024]),
            ('later_2025_2026', frame.loc[dates.year >= 2025]),
        ]
    rows = []
    for name, sub in groups:
        if sub.empty:
            continue
        y = sub.actual.to_numpy()
        baseline = scores(y, sub.yesterday.to_numpy())['BalAcc']
        for model in models:
            result = scores(y, sub[model].to_numpy())
            rows.append({'period': str(name), 'model': model, **result,
                         'gain_vs_yesterday_pp': result['BalAcc'] - baseline})
    return pd.DataFrame(rows)


def accuracy_intervals(correct, draws, rng):
    """Each row is one 48-interval day. Wilson is not used by Appendix A."""
    p = float(correct.mean())
    n = correct.size
    radius = 1.96 * np.sqrt(p * (1 - p) / n)
    hoeffding = np.sqrt(np.log(2 / .05) / (2 * n))
    daily_acc = correct.mean(axis=1)
    boot = daily_acc[rng.integers(0, len(daily_acc), (draws, len(daily_acc)))].mean(axis=1)
    lo, hi = np.percentile(boot, [2.5, 97.5]) * 100
    iid_lo, iid_hi = 100 * max(0, p - radius), 100 * min(1, p + radius)
    return {
        'Acc': 100*p, 'iid_low': iid_lo, 'iid_high': iid_hi, 'iid_width': iid_hi - iid_lo,
        'hoeffding_low': 100*max(0, p-hoeffding), 'hoeffding_high': 100*min(1, p+hoeffding),
        'day_low': lo, 'day_high': hi, 'day_width': hi-lo,
        'days': len(daily_acc), 'bootstrap_draws': draws,
    }


def monthly_intervals(frame, names, draws):
    rows = []
    rng = np.random.default_rng(SEED)
    for period, sub in frame.groupby(pd.DatetimeIndex(frame.market_day).to_period('M')):
        if not (sub.groupby('market_day').size() == 48).all():
            raise ValueError(f'Incomplete market day in {period}')
        y = sub.actual.to_numpy()
        for name in names:
            rows.append({'month': str(period), 'model': name,
                         **accuracy_intervals((y == sub[name].to_numpy()).reshape(-1, 48), draws, rng)})
    return pd.DataFrame(rows)


def run_history(data, selection, out, draws):
    mask = history_mask(data)
    frame = prediction_frame(data, mask)
    names = list(data.baseline)
    resources = []
    for family in FAMILIES:
        for version, config in [('before', defaults(family)), ('after', selection['models'][family])]:
            name = f'{family}_{version}'
            model, cols, fit_s = fit(data, config, data.through('2015-01-01'))
            start = time.perf_counter()
            frame[name] = forecast(data, model, cols, config['threshold'], mask)
            pred_s = time.perf_counter() - start
            artifact = out / f'{name}_frozen.joblib'
            joblib.dump(bundle(model, cols, config), artifact, compress=3)
            resources.append({'model': name, 'fit_s': fit_s, 'historical_predict_s': pred_s,
                              'artifact_bytes': artifact.stat().st_size})
            print(f'history {name}: {fit_s:.2f}s fit, {pred_s:.2f}s predict', flush=True)
            names.append(name)
    frame.to_csv(out / 'historical_predictions.csv.gz', compression='gzip')
    pd.DataFrame(resources).to_csv(out / 'historical_resources.csv', index=False)
    monthly = period_tables(frame, names, 'month')
    yearly = period_tables(frame, names, 'year')
    monthly.to_csv(out / 'historical_monthly.csv', index=False)
    yearly.to_csv(out / 'historical_yearly.csv', index=False)
    period_tables(frame, names, 'overall').to_csv(out / 'historical_overall.csv', index=False)
    intervals = monthly_intervals(frame, names, draws)
    intervals.to_csv(out / 'monthly_accuracy_ci.csv', index=False)
    history_diagnostics(data, frame, names, monthly, out)
    from plots import plot_history
    plot_history(frame, yearly, monthly, intervals, selection['selected_family'] + '_after', out)


def history_diagnostics(data, frame, names, monthly, out):
    rows = []
    for model, sub in monthly.groupby('model'):
        values = sub.set_index('period')['BalAcc']
        targets = {'worst_BalAcc': values.idxmin(),
                   'largest_gain_vs_yesterday': sub.loc[sub.gain_vs_yesterday_pp.idxmax(), 'period'],
                   'largest_monthly_BalAcc_drop': values.diff().idxmin()}
        for reason, period in targets.items():
            row = sub.loc[sub.period == period].iloc[0].to_dict()
            rows.append({'reason': reason, **row,
                         'change_from_previous_month_pp': values.diff().loc[period]})
    pd.DataFrame(rows).to_csv(out / 'historical_extreme_months.csv', index=False)
    for family in FAMILIES:
        model = family + '_after'
        other = monthly[monthly.model == family + '_before'].set_index('period').BalAcc
        for row in rows:
            if row['model'] == model:
                row['gain_vs_before_pp'] = row['BalAcc'] - other.loc[row['period']]
    pd.DataFrame(rows).to_csv(out / 'historical_extreme_months.csv', index=False)

    max_2010_13 = data.frame.nsw_price.loc[data.day.year <= 2013].groupby(
        data.day[data.day.year <= 2013]).max()
    cut = float(max_2010_13.quantile(.95))
    rows = []
    for high, sub in frame.groupby(frame.previous_max_price > cut):
        for name in names:
            rows.append({'condition': 'high' if high else 'other', 'train_q95_price': cut,
                         'model': name, **scores(sub.actual.to_numpy(), sub[name].to_numpy())})
    pd.DataFrame(rows).to_csv(out / 'previous_day_spike_diagnostics.csv', index=False)


def trigger_dates(signals, column, cooldown=540, budget=6):
    dates = []
    last_alarm = pd.Timestamp('2014-12-31')
    for day, alarm in signals[column].items():
        if alarm and (day-last_alarm).days >= cooldown and day < signals.index[-1]:
            dates.append(day + pd.Timedelta(days=1))
            last_alarm = day
            if len(dates) == budget:
                break
    return dates


def replay_team_detectors(data, mask):
    """Reproduce D's shared detector for verification only. Fit the unchanged sentinel."""
    x = data.x
    day = data.day
    raw = data.frame
    daily = pd.DataFrame({
        'demand': raw.nsw_demand.groupby(day).mean(),
        'temperature': raw.syd_temp.groupby(day).mean(),
        'solar': raw.syd_solar.groupby(day).mean(),
        'price': np.arcsinh(raw.nsw_price.groupby(day).mean()/100),
    })
    ref = daily.loc['2010':'2013']
    mu = ref.groupby(ref.index.month).mean().reindex(daily.index.month).to_numpy()
    sd = ref.groupby(ref.index.month).std().clip(lower=1e-6).reindex(daily.index.month).to_numpy()
    z = (daily.to_numpy()-mu) / sd
    input_stat = pd.Series(np.sqrt(np.mean(z*z, axis=1)), index=daily.index).rolling(28).mean()
    input_cut = float(input_stat.loc['2014'].quantile(.99))
    train = data.through('2014-01-01')
    val = data.valid & (day.year == 2014)
    actual = raw.nsw_demand.to_numpy()
    anchor = .5*(x.nsw_demand_lag1.to_numpy() + x.nsw_demand_lag7.to_numpy())
    errors = []
    for fit_mask, forecast_mask in [(train, val), (data.through('2015-01-01'), mask)]:
        model = HistGradientBoostingRegressor(max_iter=120, max_leaf_nodes=31,
                   learning_rate=.08, l2_regularization=10, early_stopping=False, random_state=SEED)
        model.fit(x.loc[fit_mask], (actual-anchor)[fit_mask])
        prediction = model.predict(x.loc[forecast_mask]) + anchor[forecast_mask]
        err = abs(prediction-actual[forecast_mask])/actual[forecast_mask]*100
        errors.append(pd.Series(err, index=day[forecast_mask]).groupby(level=0).mean())
    error_cut = float(errors[0].rolling(28).mean().quantile(.99))
    error_stat = pd.concat(errors).rolling(28).mean()
    signals = pd.DataFrame({'input_stat': input_stat, 'error_stat': error_stat}).loc[errors[1].index].copy()
    signals.index.name = 'observed_day'
    signals['input_threshold'] = input_cut
    signals['error_threshold'] = error_cut
    signals['input_alarm'] = signals.input_stat > input_cut
    signals['error_alarm'] = signals.error_stat > error_cut
    return signals


def add_classification_alarm(data, config, mask, frozen, signals):
    val = data.valid & (data.day.year == 2014)
    m, cols, _ = fit(data, config, data.through('2014-01-01'))
    val_pred = forecast(data, m, cols, config['threshold'], val)
    ref = pd.Series(val_pred != data.y[val], index=data.day[val]).groupby(level=0).mean()
    err = pd.Series(frozen != data.y[mask], index=data.day[mask]).groupby(level=0).mean()
    cutoff = float(ref.rolling(28).mean().quantile(.99))
    signals['classification_error'] = pd.concat([ref, err]).rolling(28).mean().reindex(signals.index)
    signals['classification_threshold'] = cutoff
    signals['classification_alarm'] = signals.classification_error > cutoff


def adapt_one(data, config, mask, dates, name, signals, sliding=False, alarm_column=None):
    pred = np.empty(int(mask.sum()), dtype=np.int8)
    days = data.day[mask]
    starts = [days[0], *dates]
    ends = [*dates, days[-1] + pd.Timedelta(days=1)]
    log = []
    for i, (start, end) in enumerate(zip(starts, ends)):
        training = data.through(start)
        if i and sliding:
            training &= data.day >= start - pd.DateOffset(years=3)
        model, cols, fit_s = fit(data, config, training)
        segment = (data.day >= start) & (data.day < end)
        before = time.perf_counter()
        pred[(days >= start) & (days < end)] = forecast(
            data, model, cols, config['threshold'], mask & segment)
        pred_s = time.perf_counter() - before
        training_last = data.day[training].max()
        if not training_last < start:
            raise AssertionError('Retraining uses future labels.')
        observed = start - pd.Timedelta(days=1)
        log.append({
            'strategy': name, 'replacement': i, 'effective_day': start,
            'training_first_day': data.day[training].min(), 'training_last_day': training_last,
            'n_train': int(training.sum()), 'window': '3 years' if i and sliding else 'expanding',
            'alarm_observed_day': observed if i and alarm_column else pd.NaT,
            'alarm_signal': alarm_column if i and alarm_column else '',
            'replayed_alarm': (bool(signals.loc[observed, alarm_column]) if i and alarm_column else None),
            'fit_s': fit_s, 'predict_s': pred_s,
        })
    if len(dates) > 6:
        raise AssertionError('Retraining budget exceeded.')
    return pred, log


def run_adaptation(data, selection, out, optional):
    mask = history_mask(data)
    frame = prediction_frame(data, mask)
    config = selection['models'][selection['selected_family']]
    signals = replay_team_detectors(data, mask)
    replayed = trigger_dates(signals, 'error_alarm')
    team_dates = list(pd.to_datetime(TEAM_RETRAIN))
    write_json(out / 'detector_audit.json', {
        'input_threshold': float(signals.input_threshold.iloc[0]),
        'demand_error_threshold': float(signals.error_threshold.iloc[0]),
        'recorded_effective_dates': TEAM_RETRAIN,
        'replayed_effective_dates': [str(d.date()) for d in replayed],
        'exact_schedule_match': replayed == team_dates,
        'existing_strategy_uses_recorded_dates': True,
    })
    frozen, log = adapt_one(data, config, mask, [], 'frozen', signals)
    frame['frozen'] = frozen
    scheduled = list(pd.to_datetime(PERIODIC))
    strategies = [
        ('periodic_expanding', scheduled, False, None),
        ('periodic_sliding', scheduled, True, None),
        ('existing_triggered_sliding', team_dates, True, 'error_alarm'),
    ]
    if optional:
        add_classification_alarm(data, config, mask, frozen, signals)
        strategies.append(('classification_triggered_sliding',
                           trigger_dates(signals, 'classification_alarm'), True, 'classification_alarm'))
    signals.to_csv(out / 'online_detector_replay.csv')
    for name, dates, sliding, signal in strategies:
        frame[name], rows = adapt_one(data, config, mask, dates, name, signals, sliding, signal)
        log.extend(rows)
        print(f'adapt {name}: {len(dates)} retrains, {sum(r["fit_s"] for r in rows):.1f}s fit', flush=True)
    frame['team_hist_periodic_expanding'], rows = adapt_one(
        data, defaults('hist'), mask, scheduled, 'team_hist_periodic_expanding', signals)
    log.extend(rows)
    log = pd.DataFrame(log)
    log.to_csv(out / 'retraining_log.csv', index=False)
    names = [*data.baseline, 'frozen', *(s[0] for s in strategies), 'team_hist_periodic_expanding']
    overall = period_tables(frame, names, 'overall')
    overall.to_csv(out / 'strategy_periods.csv', index=False)
    period_tables(frame, names, 'year').to_csv(out / 'strategy_yearly.csv', index=False)
    period_tables(frame, names, 'month').to_csv(out / 'strategy_monthly.csv', index=False)
    monthly_intervals(frame, names, 1000).to_csv(out / 'strategy_monthly_accuracy_ci.csv', index=False)
    frame.to_csv(out / 'strategy_predictions.csv.gz', compression='gzip')
    eligible = ['frozen', *(s[0] for s in strategies)]
    dev = overall.loc[(overall.period == 'development_2015_2024') & overall.model.isin(eligible)]
    selected = dev.sort_values(['BalAcc', 'Acc'], ascending=False, kind='stable').iloc[0].model
    original = overall.loc[overall.model == 'team_hist_periodic_expanding'].set_index('period')
    candidate = overall.loc[overall.model == selected].set_index('period')
    comparison = pd.DataFrame({
        'candidate_BalAcc': candidate.BalAcc, 'team_BalAcc': original.BalAcc,
        'gain_vs_team_pp': candidate.BalAcc - original.BalAcc,
        'candidate_Acc': candidate.Acc, 'team_Acc': original.Acc,
    })
    comparison.to_csv(out / 'candidate_vs_team.csv')
    weekly_analogues(frame, selected, out)
    prepare_candidate(data, config, selected, out)
    from plots import plot_adaptation
    plot_adaptation(frame, names, signals, log, out)
    return selected


def weekly_analogues(frame, selected, out):
    rows = []
    for _, group in frame.groupby(pd.DatetimeIndex(frame.market_day).year):
        if group.market_day.iloc[0].year < 2025:
            continue
        days = group.market_day.drop_duplicates().tolist()
        for j in range(0, len(days)-6, 7):
            sub = group.loc[group.market_day.isin(days[j:j+7])]
            rows.append({'week_start': days[j], 'week_end': days[j+6],
                         **scores(sub.actual.to_numpy(), sub[selected].to_numpy())})
    weeks = pd.DataFrame(rows)
    weeks.to_csv(out / 'historical_week_analogues.csv', index=False)
    if not weeks.empty:
        values = weeks.BalAcc
        write_json(out / 'historical_week_summary.json', {
            'n': len(values), 'median': float(values.median()),
            'empirical_2_5': float(values.quantile(.025)),
            'empirical_97_5': float(values.quantile(.975)),
            'interpretation': 'Historical weeks only, not a calibrated prediction interval.',
        })


def prepare_candidate(data, config, selected, out):
    import importlib
    import platform
    from handoff import predict_price_up

    cutoff = pd.Timestamp('2026-11-01')
    training = data.through(cutoff)
    if selected.endswith('sliding'):
        training &= data.day >= cutoff - pd.DateOffset(years=3)
    model, cols, fit_s = fit(data, config, training)
    artifact = out / 'C_classificationandidate.joblib'
    joblib.dump(bundle(model, cols, config), artifact, compress=3)
    start = time.perf_counter()
    loaded = joblib.load(artifact)
    load_s = time.perf_counter() - start
    from run import official, shared_feature_function
    transform, _ = shared_feature_function()
    predict_s = []
    for day in data.day.unique()[-14:]:
        hist, weather = official.make_inputs(data.frame, day)
        start = time.perf_counter()
        p = predict_price_up(loaded, hist, weather, transform)
        predict_s.append(time.perf_counter()-start)
        offline = predict_probability(model, data.x.loc[p.index], cols) >= config['threshold']
        if len(p) != 48 or not p.index.equals(weather.index) or not np.array_equal(p.to_numpy(), offline):
            raise AssertionError('Online classification parity failed.')
    write_json(out / 'candidate_manifest.json', {
        'path': artifact.name, 'strategy': selected, 'config': config, 'columns': cols,
        'training_first_market_day': str(data.day[training].min().date()),
        'training_last_market_day': str(data.day[training].max().date()),
        'n_train': int(training.sum()), 'fit_s': fit_s, 'artifact_bytes': artifact.stat().st_size,
        'load_s': load_s, 'forecast_max_s_14_days': max(predict_s),
        'local_offline_online_parity_days': 14, 'platform': platform.platform(),
        'python': platform.python_version(),
        'versions': {k: importlib.import_module(k).__version__ for k in
                     ('numpy', 'pandas', 'sklearn', 'joblib', 'lightgbm')},
        'fit_production_at_submission_cutoff': True,
        'official_combined_linux_checker': 'not run for this classification-only artifact',
    })
