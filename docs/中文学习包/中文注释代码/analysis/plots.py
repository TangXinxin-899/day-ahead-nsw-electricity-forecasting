# 中文学习注释版：读取结果直接绘制九张证据图。图中英文保留原样，中文解读见第 04 文档。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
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
# 中文说明：统一整理布局、保存 PNG 并关闭画布，避免累计内存。
def save(fig,name):
    fig.tight_layout(); fig.savefig(O/(name+'.png'),bbox_inches='tight'); plt.close(fig)

# 图 01：冻结线性/树与两条基线的逐月需求 MAPE、价格准确率；冻结曲线阴影是日块区间。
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
# 图 02：四种策略的逐月比较，价格此图用 BalAcc，不能误当准确率区间图。
for name in ['frozen_selected','periodic_expanding','periodic_sliding','triggered_sliding']:
    t=m[m.model==name]
    for ax,metric in zip(axs,['MAPE','BalAcc']): ax.plot(t.date,t[metric],label=name,lw=1)
axs[0].set_ylabel('Demand MAPE (%)'); axs[1].set_ylabel('Price balanced accuracy (%)'); axs[1].set_xlabel('Forecast month (AEST)'); axs[0].legend(ncol=2)
save(fig,'02_adaptation_monthly')
# 图 03：独立法与整日法区间宽度，纵轴为百分点。
t=m[m.model=='frozen_selected']; fig,axs=plt.subplots(1,2,figsize=(11,3.6))
for ax,metric in zip(axs,['MAPE','Acc']):
    ax.plot(t.date,t[metric+'_iid_hi']-t[metric+'_iid_lo'],label='Half-hour independent normal')
    ax.plot(t.date,t[metric+'_day_hi']-t[metric+'_day_lo'],label='Whole-day bootstrap (1,000 draws)')
    ax.set_ylabel(metric+' CI width (percentage points)'); ax.set_xlabel('Forecast month'); ax.tick_params(axis='x',rotation=25)
axs[0].legend(fontsize=8); save(fig,'03_interval_widths')
# 图 04：固定日类型的归一化中心曲线与逐年占比。
profiles=pd.read_csv(R/'cluster_profiles.csv'); shares=pd.read_csv(R/'cluster_year_shares.csv',index_col=0)
fig,axs=plt.subplots(1,2,figsize=(11,3.7))
for c in profiles: axs[0].plot(np.arange(48)/2,profiles[c],label='Cluster '+c)
axs[0].set_xlabel('Interval start hour (AEST)'); axs[0].set_ylabel('Demand / daily mean'); axs[0].legend()
shares.plot.area(ax=axs[1],stacked=True); axs[1].set_xlabel('Year'); axs[1].set_ylabel('Share of complete days'); axs[1].legend(title='Cluster')
save(fig,'04_daytypes')
# 图 05：输入/误差滚动统计和固定阈值；竖线仅标实际触发替换日。
d=pd.read_csv(R/'drift_daily.csv',parse_dates=['observed_day']); fig,axs=plt.subplots(2,1,figsize=(11,6),sharex=True)
for ax,prefix in zip(axs,['input','error']):
    ax.plot(d.observed_day,d[prefix+'_stat'],lw=.8); ax.axhline(d[prefix+'_threshold'].iloc[0],color='red',ls='--',label='2014 99th percentile')
    ax.set_ylabel('Input RMS z-score (28 days)' if prefix=='input' else 'Frozen demand MAPE (28 days, %)'); ax.legend()
logs=pd.read_csv(R/'retraining_log.csv'); dates=pd.to_datetime(logs[logs.strategy=='triggered_sliding'].effective_day.unique())
for date in dates:
    for ax in axs: ax.axvline(date,color='black',alpha=.3,lw=.7)
axs[1].set_xlabel('Observed day; vertical lines: next-day model replacements'); save(fig,'05_drift_and_retrains')
# 图 06：特征组置换造成的性能下降，横轴为百分点，不能解释为因果作用。
imp=pd.read_csv(R/'feature_importance.csv'); fig,axs=plt.subplots(1,2,figsize=(11,4))
for ax,task in zip(axs,['reg','clf']):
    t=imp[imp.task==task]; ax.barh(t.group,t.metric_loss,xerr=t['std']); ax.set_xlabel('2014 MAPE increase (pp)' if task=='reg' else '2014 balanced accuracy decrease (pp)'); ax.set_title('Demand residual' if task=='reg' else 'Price classification')
save(fig,'06_feature_importance')
# 图 07：选定 2026 年一周的真实/预测需求与价格标签对照。
p=pd.read_csv(R/'selected_predictions.csv.gz',parse_dates=['timestamp']); p=p[(p.timestamp>='2026-01-12 00:30')&(p.timestamp<='2026-01-19 00:00')]
fig,axs=plt.subplots(2,1,figsize=(11,6),sharex=True)
axs[0].plot(p.timestamp,p.truth_demand,label='Observed'); axs[0].plot(p.timestamp,p.pred_demand,label='Forecast'); axs[0].set_ylabel('NSW demand (MW)'); axs[0].legend()
axs[1].scatter(p.timestamp,p.truth_price_up,s=7,label='Observed'); axs[1].plot(p.timestamp,p.pred_price_up,lw=.6,alpha=.6,label='Forecast'); axs[1].set_ylabel('Price direction (0 / 1)'); axs[1].set_xlabel('Interval end (AEST)'); axs[1].legend(); save(fig,'07_forecast_example')
# 图 08：日类型中心距离与误差、参照外日比例的关联。
daily=pd.read_csv(R/'daily_metrics.csv',parse_dates=['day']); dt=pd.read_csv(R/'daytypes.csv',parse_dates=['day']); chosen=daily[daily.model=='frozen_selected'].merge(dt,on='day'); fig,axs=plt.subplots(1,2,figsize=(11,3.7))
axs[0].scatter(chosen.distance,chosen.MAPE,s=3,alpha=.15); axs[0].set_xlabel('Distance to training day-type centre (PCA space)'); axs[0].set_ylabel('Frozen demand daily MAPE (%)')
annual=chosen.groupby('year')[['MAPE','out_of_reference']].mean(); axs[1].plot(annual.index,annual.MAPE,label='MAPE (%)'); axs[1].plot(annual.index,annual.out_of_reference*100,label='Out-of-reference days (%)'); axs[1].set_xlabel('Year'); axs[1].set_ylabel('Percent'); axs[1].legend(); save(fig,'08_daytype_shift_error')
print('Saved',len(list(O.glob('*.png'))),'figures')
# 图 09：同一月曲线叠加独立法和日块法两种 95% 区间。
t=m[m.model=='frozen_selected']; fig,axs=plt.subplots(2,1,figsize=(11,6),sharex=True)
for ax,metric in zip(axs,['MAPE','Acc']):
    ax.fill_between(t.date,t[metric+'_day_lo'],t[metric+'_day_hi'],alpha=.22,color='tab:blue',label='Whole-day bootstrap 95%')
    ax.fill_between(t.date,t[metric+'_iid_lo'],t[metric+'_iid_hi'],alpha=.45,color='tab:orange',label='Half-hour iid normal 95%')
    ax.plot(t.date,t[metric],color='black',lw=.7)
    ax.set_ylabel('Demand MAPE (%)' if metric=='MAPE' else 'Price accuracy (%)'); ax.legend(fontsize=8)
axs[-1].set_xlabel('Forecast month (AEST)'); save(fig,'09_monthly_both_intervals')
