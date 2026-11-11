"""Scientific figures from checked local tables and the original monthly evidence."""
import os
os.environ['MPLCONFIGDIR']='/private/tmp/comp9417-d-review-mpl'
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
O=Path(__file__).resolve().parents[1];R=Path('/Users/tangxinxin/Documents/ChatGPT/02-26t3/comp9417-group-project/results')
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'figure.dpi':160})
colors={'frozen_selected':'#64748b','periodic_expanding':'#2563eb','periodic_sliding':'#d97706','triggered_sliding':'#059669'}
labels={'frozen_selected':'Frozen selected','periodic_expanding':'Periodic expanding','periodic_sliding':'Periodic 3-year sliding','triggered_sliding':'Triggered 3-year sliding'}
m=pd.read_csv(R/'monthly_metrics_ci.csv');m['date']=pd.to_datetime(m.month)
fig,axs=plt.subplots(2,1,figsize=(12,7),sharex=True)
for name in labels:
 t=m[m.model==name]
 for ax,metric in zip(axs,['MAPE','BalAcc']):ax.plot(t.date,t[metric],label=labels[name],color=colors[name],lw=1)
for ax in axs:
 ax.axvspan(pd.Timestamp('2025-01-01'),pd.Timestamp('2026-11-01'),color='#e2e8f0',alpha=.55,zorder=-3)
 ax.axvline(pd.Timestamp('2025-01-01'),color='#475569',ls='--',lw=.8)
 ax.grid(alpha=.15)
axs[0].set_ylabel('Demand MAPE (%)');axs[1].set_ylabel('Price balanced accuracy (%)');axs[1].set_xlabel('Forecast month (market time: AEST)')
axs[0].legend(ncol=2,fontsize=9);axs[0].set_title('Adaptation strategies | shaded period: reserved check, Jan 2025–Oct 2026',loc='left')
fig.tight_layout();fig.savefig(O/'figures/02_adaptation_monthly_review.png',bbox_inches='tight');plt.close(fig)
d=pd.read_csv(R/'drift_daily.csv',parse_dates=['observed_day']);t=pd.read_csv(O/'tables/replacement_timeline.csv',parse_dates=['effective_day'])
dates=t[t.strategy=='triggered_sliding'].effective_day.tolist()
fig,axs=plt.subplots(2,1,figsize=(12,7),sharex=True)
for ax,prefix,label in zip(axs,['input','error'],['Input statistic: 28-day RMS-z mean','Frozen sentinel: 28-day MAPE (%)']):
 ax.plot(d.observed_day,d[prefix+'_stat'],color='#2563eb',lw=.8,label='Observed statistic')
 ax.axhline(d[prefix+'_threshold'].iloc[0],color='#dc2626',ls='--',lw=1,label=f"2014 99th percentile = {d[prefix+'_threshold'].iloc[0]:.4f}")
 for x in dates:ax.axvline(x,color='#111827',alpha=.40,lw=.8)
 ax.axvspan(dates[-1],d.observed_day.max(),color='#fef3c7',alpha=.55,zorder=-3)
 ax.set_ylabel(label);ax.grid(alpha=.15);ax.legend(loc='upper left',fontsize=8)
axs[0].set_title('Detector signals | vertical lines: actual triggered replacements',loc='left')
axs[1].set_xlabel('Observed market day (AEST); yellow: no triggered retraining budget remains')
fig.tight_layout();fig.savefig(O/'figures/05_drift_and_retrains_review.png',bbox_inches='tight');plt.close(fig)
# 显式区分每日报警和模型替换，画固定的三种策略时间轴。
fig,axs=plt.subplots(3,1,figsize=(12,6),sharex=True,gridspec_kw={'height_ratios':[1,1,.9]})
for ax,prefix in zip(axs[:2],['input','error']):
 alarm=d[prefix+'_alarm'];ax.fill_between(d.observed_day,0,alarm.astype(int),step='mid',color='#cbd5e1',label=f'{prefix.capitalize()} alarm days')
 ax.set_yticks([]);ax.set_ylim(0,1.4);ax.set_ylabel(prefix.capitalize()+' alarms');ax.legend(fontsize=8,loc='upper left')
for i,(name,label) in enumerate([('periodic_expanding','Periodic expanding'),('periodic_sliding','Periodic sliding'),('triggered_sliding','Triggered sliding')]):
 x=t[t.strategy==name].effective_day
 axs[2].scatter(x,[i]*len(x),s=36,color=colors[name],label=label)
 if name=='triggered_sliding':
  for j,xj in enumerate(x,1):axs[2].annotate(str(j),(xj,i),xytext=(0,7),textcoords='offset points',ha='center',fontsize=8)
axs[2].set_yticks([0,1,2],['Periodic expanding','Periodic sliding','Triggered sliding']);axs[2].set_ylim(-.5,2.7);axs[2].set_xlabel('Effective market day (AEST); each marker replaces both task models once')
axs[0].set_title('Alarm persistence and actual replacement schedules are different quantities',loc='left')
for ax in axs:ax.grid(axis='x',alpha=.15)
fig.tight_layout();fig.savefig(O/'figures/alarm_replacement_timeline.png',bbox_inches='tight');plt.close(fig)
print('Saved three local review figures.')
