"""Plots generated from the saved classification evidence."""

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


def save(fig, out, name):
    fig.savefig(out / name, dpi=160, bbox_inches='tight')
    plt.close(fig)


def plot_history(frame, yearly, monthly, intervals, winner, out):
    palette = {'logistic_after': '#775da6', 'hist_after': '#147c80',
               'lightgbm_after': '#cb5d2e', 'yesterday': '#555555'}
    fig, ax = plt.subplots(figsize=(10, 4), layout='constrained')
    for name, color in palette.items():
        sub = yearly.loc[yearly.model == name]
        ax.plot(sub.period, sub.BalAcc, marker='o', color=color, label=name)
    ax.set(xlabel='Market year (2026 through October)', ylabel='Balanced accuracy (%)',
           title='Frozen classifiers and yesterday baseline')
    ax.legend(ncol=2)
    ax.grid(alpha=.2)
    save(fig, out, '01_frozen_annual.png')

    names = [f'{family}_{version}' for family in ('logistic', 'hist', 'lightgbm')
             for version in ('before', 'after')]
    fig, axes = plt.subplots(3, 2, figsize=(14, 8), sharex=True, sharey=True, layout='constrained')
    for ax, name in zip(axes.flat, names):
        sub = intervals.loc[intervals.model == name]
        dates = pd.to_datetime(sub.month)
        ax.fill_between(dates, sub.day_low, sub.day_high, color='#66a6bc', alpha=.32,
                        label='Whole-day bootstrap')
        ax.fill_between(dates, sub.iid_low, sub.iid_high, color='#ed9466', alpha=.55,
                        label='Half-hours independent')
        ax.plot(dates, sub.Acc, color='#153b55', linewidth=.8, label='Monthly accuracy')
        ax.set_title(name)
        ax.grid(alpha=.2)
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, ncol=3, loc='outside upper center')
    fig.supxlabel('Market month')
    fig.supylabel('Accuracy (%)')
    save(fig, out, '02_monthly_accuracy_intervals.png')

    sub = monthly.loc[monthly.model == winner]
    worst_month = sub.loc[sub.BalAcc.idxmin(), 'period']
    month = frame.loc[pd.DatetimeIndex(frame.market_day).to_period('M') == worst_month]
    daily_errors = (month[winner] != month.actual).groupby(month.market_day).mean()
    chosen = daily_errors.idxmax()
    sample = month.loc[month.market_day == chosen]
    sample.to_csv(out / 'representative_day.csv')
    fig, axes = plt.subplots(2, 1, figsize=(11, 6), sharex=True, layout='constrained')
    x = np.arange(1, 49)
    axes[0].plot(x, sample.actual_price, label='Actual NSW price', color='#153b55')
    axes[0].axhline(sample.previous_mean_price.iloc[0], color='#cb5d2e', linestyle='--',
                    label='Previous market day mean')
    axes[0].set(ylabel='Price (AUD/MWh)', title=f'High-error day in weakest month: {chosen.date()}')
    axes[0].legend()
    for name, marker, position in [('actual', 'o', 0), (winner, 'x', 1), ('yesterday', 's', 2)]:
        axes[1].scatter(x, position+sample[name]*.36, marker=marker, s=16)
    axes[1].set(xlabel='Half-hour interval (market day)', ylabel='Lower = 0, upper = 1',
                yticks=[.18, 1.18, 2.18], yticklabels=['Actual', winner, 'Yesterday'])
    axes[1].grid(alpha=.2)
    save(fig, out, '03_representative_day.png')

    fig, ax = plt.subplots(figsize=(10, 4), layout='constrained')
    dates = pd.to_datetime(sub.period)
    ax.plot(dates, sub.positive_pct, color='#333333', label='Actual positive share')
    ax.plot(dates, sub.recall_0, color='#146c90', alpha=.85, label='Class 0 recall')
    ax.plot(dates, sub.recall_1, color='#c3542a', alpha=.85, label='Class 1 recall')
    ax.set(xlabel='Market month', ylabel='Percent', title=f'Class share and recall: {winner}')
    ax.legend(ncol=3)
    ax.grid(alpha=.2)
    save(fig, out, '04_class_balance_recall.png')


def plot_adaptation(frame, names, signals, log, out):
    from history import period_tables
    annual = period_tables(frame, names, 'year')
    fig, ax = plt.subplots(figsize=(10, 4.8), layout='constrained')
    for name in names:
        if name == 'last_week':
            continue
        sub = annual.loc[annual.model == name]
        ax.plot(sub.period, sub.BalAcc, marker='.', label=name)
    ax.set(xlabel='Market year (2026 through October)', ylabel='Balanced accuracy (%)',
           title='Classification adaptation strategies')
    ax.legend(ncol=2, fontsize=8)
    ax.grid(alpha=.2)
    save(fig, out, '05_adaptation.png')

    rows = [('input_stat', 'input_threshold', 'Input statistic', ''),
            ('error_stat', 'error_threshold', 'Demand MAPE (%)', 'existing_triggered_sliding')]
    if 'classification_error' in signals:
        rows.append(('classification_error', 'classification_threshold', 'Classification error rate',
                     'classification_triggered_sliding'))
    fig, axes = plt.subplots(len(rows), 1, figsize=(11, 2.6*len(rows)), sharex=True, layout='constrained')
    for ax, (stat, cut, label, strategy) in zip(axes, rows):
        ax.plot(signals.index, signals[stat], color='#28647c', linewidth=.8)
        ax.axhline(signals[cut].iloc[0], color='#bb532f', linestyle='--', label='Alarm threshold')
        dates = log.loc[(log.strategy == strategy) & (log.replacement > 0), 'effective_day']
        for day in dates:
            ax.axvline(day, color='#663888', alpha=.65, linewidth=.8)
        ax.set_ylabel(label)
        ax.legend(loc='upper right')
        ax.grid(alpha=.2)
    axes[0].set_title('Online detector replay and effective replacement dates (vertical lines)')
    axes[-1].set_xlabel('Observed market day')
    save(fig, out, '06_online_detectors.png')
