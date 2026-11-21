# Generate nine figures directly from results. See the code and results guide for interpretation.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
"""Create labelled figures directly from experiment outputs (no manual numbers)."""
import os
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/comp9417-mpl')
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'results'; O=R/'figures'; O.mkdir(exist_ok=True)
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':140})
# Arrange the layout, save the PNG and close the figure to release memory.
def save(fig,name):
    fig.tight_layout(); fig.savefig(O/(name+'.png'),bbox_inches='tight'); plt.close(fig)

# Figure 01. Monthly demand MAPE and price accuracy for frozen linear and tree models and both baselines. Shading shows day-block intervals.
m=pd.read_csv(R/'monthly_metrics_ci.csv'); m['date']=pd.to_datetime(m.month)
fig,axs=plt.subplots(2,1,figsize=(11,7),sharex=True)
for name in ['baseline_1','baseline_7','frozen_linear','frozen_tree']:
    t=m[m.model==name]
    for ax,metric in zip(axs,['MAPE','Acc']):
        line,=ax.plot(t.date,t[metric],label=name,lw=1)
        if name.startswith('frozen'):
            ax.fill_between(t.date,t[metric+'_day_lo'],t[metric+'_day_hi'],color=line.get_color(),alpha=.12)
axs[0].set_ylabel('Demand MAPE (%)'); axs[1].set_ylabel('Price accuracy (%)'); axs[1].set_xlabel('Forecast month (AEST)'); axs[0].legend(ncol=2)
save(fig,'01_frozen_monthly')
fig,axs=plt.subplots(2,1,figsize=(11,7),sharex=True)
# Figure 02. Monthly comparison of four strategies using balanced accuracy for price classification.
for name in ['frozen_selected','periodic_expanding','periodic_sliding','triggered_sliding']:
    t=m[m.model==name]
    for ax,metric in zip(axs,['MAPE','BalAcc']): ax.plot(t.date,t[metric],label=name,lw=1)
axs[0].set_ylabel('Demand MAPE (%)'); axs[1].set_ylabel('Price balanced accuracy (%)'); axs[1].set_xlabel('Forecast month (AEST)'); axs[0].legend(ncol=2)
save(fig,'02_adaptation_monthly')
# Figure 03. Interval widths for independent half-hours and whole-day resampling, in percentage points.
t=m[m.model=='frozen_selected']; fig,axs=plt.subplots(1,2,figsize=(11,3.6))
for ax,metric in zip(axs,['MAPE','Acc']):
    ax.plot(t.date,t[metric+'_iid_hi']-t[metric+'_iid_lo'],label='Half-hour independent normal')
    ax.plot(t.date,t[metric+'_day_hi']-t[metric+'_day_lo'],label='Whole-day bootstrap (1,000 draws)')
    ax.set_ylabel(metric+' CI width (percentage points)'); ax.set_xlabel('Forecast month'); ax.tick_params(axis='x',rotation=25)
axs[0].legend(fontsize=8); save(fig,'03_interval_widths')
# Figure 04. Normalised fixed day-type centroids and their yearly shares.
profiles=pd.read_csv(R/'cluster_profiles.csv'); shares=pd.read_csv(R/'cluster_year_shares.csv',index_col=0)
fig,axs=plt.subplots(1,2,figsize=(11,3.7))
for c in profiles: axs[0].plot(np.arange(48)/2,profiles[c],label='Cluster '+c)
axs[0].set_xlabel('Interval start hour (AEST)'); axs[0].set_ylabel('Demand / daily mean'); axs[0].legend()
shares.plot.area(ax=axs[1],stacked=True); axs[1].set_xlabel('Year'); axs[1].set_ylabel('Share of complete days'); axs[1].legend(title='Cluster')
save(fig,'04_daytypes')
# Figure 05. Rolling input and error statistics with fixed thresholds. Vertical lines show actual triggered replacements.
d=pd.read_csv(R/'drift_daily.csv',parse_dates=['observed_day']); fig,axs=plt.subplots(2,1,figsize=(11,6),sharex=True)
for ax,prefix in zip(axs,['input','error']):
    ax.plot(d.observed_day,d[prefix+'_stat'],lw=.8); ax.axhline(d[prefix+'_threshold'].iloc[0],color='red',ls='--',label='2014 99th percentile')
    ax.set_ylabel('Input RMS z-score (28 days)' if prefix=='input' else 'Frozen demand MAPE (28 days, %)'); ax.legend()
logs=pd.read_csv(R/'retraining_log.csv'); dates=pd.to_datetime(logs[logs.strategy=='triggered_sliding'].effective_day.unique())
for date in dates:
    for ax in axs: ax.axvline(date,color='black',alpha=.3,lw=.7)
axs[1].set_xlabel('Observed day; vertical lines: next-day model replacements'); save(fig,'05_drift_and_retrains')
# Figure 06. Performance loss after permuting feature groups, in percentage points. This measures predictive importance.
imp=pd.read_csv(R/'feature_importance.csv'); fig,axs=plt.subplots(1,2,figsize=(11,4))
for ax,task in zip(axs,['reg','clf']):
    t=imp[imp.task==task]; ax.barh(t.group,t.metric_loss,xerr=t['std']); ax.set_xlabel('2014 MAPE increase (pp)' if task=='reg' else '2014 balanced accuracy decrease (pp)'); ax.set_title('Demand residual' if task=='reg' else 'Price classification')
save(fig,'06_feature_importance')
# Figure 07. Observed and predicted demand and price classes over one selected week in 2026.
p=pd.read_csv(R/'selected_predictions.csv.gz',parse_dates=['timestamp']); p=p[(p.timestamp>='2026-01-12 00:30')&(p.timestamp<='2026-01-19 00:00')]
fig,axs=plt.subplots(2,1,figsize=(11,6),sharex=True)
axs[0].plot(p.timestamp,p.truth_demand,label='Observed'); axs[0].plot(p.timestamp,p.pred_demand,label='Forecast'); axs[0].set_ylabel('NSW demand (MW)'); axs[0].legend()
axs[1].scatter(p.timestamp,p.truth_price_up,s=7,label='Observed'); axs[1].plot(p.timestamp,p.pred_price_up,lw=.6,alpha=.6,label='Forecast'); axs[1].set_ylabel('Price direction (0 / 1)'); axs[1].set_xlabel('Interval end (AEST)'); axs[1].legend(); save(fig,'07_forecast_example')
# Figure 08. Associations between distance from day-type centroids, error and the share outside the reference.
daily=pd.read_csv(R/'daily_metrics.csv',parse_dates=['day']); dt=pd.read_csv(R/'daytypes.csv',parse_dates=['day']); chosen=daily[daily.model=='frozen_selected'].merge(dt,on='day'); fig,axs=plt.subplots(1,2,figsize=(11,3.7))
axs[0].scatter(chosen.distance,chosen.MAPE,s=3,alpha=.15); axs[0].set_xlabel('Distance to training day-type centre (PCA space)'); axs[0].set_ylabel('Frozen demand daily MAPE (%)')
annual=chosen.groupby('year')[['MAPE','out_of_reference']].mean(); axs[1].plot(annual.index,annual.MAPE,label='MAPE (%)'); axs[1].plot(annual.index,annual.out_of_reference*100,label='Out-of-reference days (%)'); axs[1].set_xlabel('Year'); axs[1].set_ylabel('Percent'); axs[1].legend(); save(fig,'08_daytype_shift_error')
print('Saved',len(list(O.glob('*.png'))),'figures')
# Figure 09. Overlay 95% intervals from independent half-hours and day blocks on the same monthly series.
t=m[m.model=='frozen_selected']; fig,axs=plt.subplots(2,1,figsize=(11,6),sharex=True)
for ax,metric in zip(axs,['MAPE','Acc']):
    ax.fill_between(t.date,t[metric+'_day_lo'],t[metric+'_day_hi'],alpha=.22,color='tab:blue',label='Whole-day bootstrap 95%')
    ax.fill_between(t.date,t[metric+'_iid_lo'],t[metric+'_iid_hi'],alpha=.45,color='tab:orange',label='Half-hour iid normal 95%')
    ax.plot(t.date,t[metric],color='black',lw=.7)
    ax.set_ylabel('Demand MAPE (%)' if metric=='MAPE' else 'Price accuracy (%)'); ax.legend(fontsize=8)
axs[-1].set_xlabel('Forecast month (AEST)'); save(fig,'09_monthly_both_intervals')
