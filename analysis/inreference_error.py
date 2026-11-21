"""Frozen-model error by year on days whose demand shape stays close to the 2010-2013 day types.

If error rises on in-reference days, demand-shape shift alone does not explain the degradation.
Day types use each day's realised profile, so this is retrospective analysis, not a model input.
Reads results/daily_metrics.csv and results/daytypes.csv; writes new files only.
Usage: python analysis/inreference_error.py
"""
import os
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/comp9417-mpl')
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'results'; FIG=R/'figures'

d=pd.read_csv(R/'daily_metrics.csv',parse_dates=['day']); t=pd.read_csv(R/'daytypes.csv',parse_dates=['day'])
m=d[d.model.isin(['frozen_tree','baseline_1'])].merge(t[['day','year','cluster','out_of_reference']],on='day')
m['month']=m.day.dt.month; m['reference']=m.out_of_reference.map({False:'in',True:'out'})
g=m.groupby(['model','year','reference'])
long=g.agg(days=('day','size'),MAPE=('MAPE','mean'),Acc=('Acc','mean')).reset_index()
# Month-adjusted MAPE averages monthly means, so a changing seasonal mix of in-reference days carries less weight.
adj=m.groupby(['model','year','reference','month']).MAPE.mean().groupby(['model','year','reference']).mean().rename('MAPE_month_adjusted').reset_index()
long=long.merge(adj,on=['model','year','reference'])
long.merge(m.groupby(['model','year','reference','cluster']).size().unstack(fill_value=0).add_prefix('days_cluster_').reset_index(),on=['model','year','reference']).to_csv(R/'inreference_error_long.csv',index=False)
w=long.pivot_table(index='year',columns=['model','reference'],values=['days','MAPE','MAPE_month_adjusted','Acc'])
wide=pd.DataFrame({'in_reference_days':w['days','frozen_tree','in'],'out_of_reference_days':w['days','frozen_tree','out'],
    'frozen_MAPE_in':w['MAPE','frozen_tree','in'],'frozen_MAPE_out':w['MAPE','frozen_tree','out'],
    'frozen_MAPE_in_month_adjusted':w['MAPE_month_adjusted','frozen_tree','in'],'baseline_MAPE_in':w['MAPE','baseline_1','in'],
    'frozen_to_baseline_MAPE_in':w['MAPE','frozen_tree','in']/w['MAPE','baseline_1','in'],
    'frozen_Acc_in':w['Acc','frozen_tree','in'],'baseline_Acc_in':w['Acc','baseline_1','in']}).reset_index()
wide.to_csv(R/'inreference_error_by_year.csv',index=False)
fig,axs=plt.subplots(1,2,figsize=(10,3.8))
axs[0].plot(wide.year,wide.frozen_MAPE_in,'o-',label='Frozen tree, in-reference days')
axs[0].plot(wide.year,wide.frozen_MAPE_out,'s--',label='Frozen tree, out-of-reference days')
axs[0].plot(wide.year,wide.baseline_MAPE_in,'^:',label='Yesterday baseline, in-reference days')
axs[0].set_ylabel('Mean daily demand MAPE (%)'); axs[0].legend(fontsize=8)
axs[1].plot(wide.year,wide.frozen_to_baseline_MAPE_in,'o-')
axs[1].set_ylabel('Frozen ÷ baseline MAPE, in-reference days (ratio)')
for ax in axs: ax.set_xlabel('Forecast year (2026: Jan–Oct)')
fig.tight_layout(); fig.savefig(FIG/'11_inreference_error.png',bbox_inches='tight'); plt.close(fig)
print(wide.round(3).to_string(index=False))
