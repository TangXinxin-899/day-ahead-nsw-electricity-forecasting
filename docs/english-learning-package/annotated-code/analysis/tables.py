# Compute alarm episodes, development and reserved summaries, interval widths and associations from existing results.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
"""Generate numerical evidence, later-period checks and contiguous alarm episodes."""
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score
# Resolve the project root from the script location so it works from any current directory.
ROOT=Path(__file__).resolve().parents[1]; R=ROOT/'results'
m=pd.read_csv(R/'monthly_metrics_ci.csv'); d=pd.read_csv(R/'drift_daily.csv',parse_dates=['observed_day']); logs=pd.read_csv(R/'retraining_log.csv')
rows=[]
for prefix in ['input','error']:
    # Group consecutive alarm days into episodes. A multi-day episode can span several days without another model replacement.
    alarm=d[prefix+'_alarm'].astype(bool); group=(alarm!=alarm.shift()).cumsum()
    for _,part in d[alarm].groupby(group[alarm]):
        rows.append(dict(detector=prefix,start=str(part.observed_day.min().date()),end=str(part.observed_day.max().date()),alarm_days=len(part),peak_stat=float(part[prefix+'_stat'].max())))
pd.DataFrame(rows).to_csv(R/'alarm_episodes.csv',index=False)
summary=[]
for name,t in m.groupby('model'):
    for period,mask in [('development_2015_2024',t.month<'2025'),('reserved_2025_2026',t.month>='2025')]:
        p=t.loc[mask]; row={'model':name,'period':period,'half_hours':int(p.n.sum())}
        # Weight additive metrics by the half-hour count. Recompute balanced accuracy from individual labels.
        for metric in ['MAPE','MAE','Acc']: row[metric]=float(np.average(p[metric],weights=p.n))
        summary.append(row)
pd.DataFrame(summary).to_csv(R/'development_reserved_summary.csv',index=False)
# Pooled BA is not the mean of monthly/yearly BA: calculate from interval labels.
p=pd.read_csv(R/'selected_predictions.csv.gz',parse_dates=['timestamp']); starts=p.timestamp-pd.Timedelta(minutes=30); selected=[]
for name,mask in [('development_2015_2024',starts.dt.year<=2024),('reserved_2025_2026',starts.dt.year>=2025)]:
    t=p.loc[mask]; selected.append(dict(period=name,MAPE=float((abs(t.truth_demand-t.pred_demand)/t.truth_demand).mean()*100),MAE=float(abs(t.truth_demand-t.pred_demand).mean()),Acc=float(t.truth_price_up.eq(t.pred_price_up).mean()*100),BalAcc=float(balanced_accuracy_score(t.truth_price_up,t.pred_price_up)*100)))
pd.DataFrame(selected).to_csv(R/'selected_reserved_check.csv',index=False)
ci=[]
for name,t in m.groupby('model'):
    # Weight additive metrics by the half-hour count. Recompute balanced accuracy from individual labels.
    for metric in ['MAPE','Acc']:
        # Compare independent and day-block widths and calculate the median of the monthly width ratios.
        iid=t[metric+'_iid_hi']-t[metric+'_iid_lo']; block=t[metric+'_day_hi']-t[metric+'_day_lo']
        ci.append(dict(model=name,metric=metric,median_iid_width=float(iid.median()),median_day_width=float(block.median()),median_width_ratio=float((block/iid).median())))
pd.DataFrame(ci).to_csv(R/'interval_width_summary.csv',index=False)
daily=pd.read_csv(R/'daily_metrics.csv',parse_dates=['day']); dt=pd.read_csv(R/'daytypes.csv',parse_dates=['day']); joined=daily[daily.model=='frozen_selected'].merge(dt,on='day').merge(d,left_on='day',right_on='observed_day'); assoc=[]
for feature in ['input_alarm','error_alarm','out_of_reference']:
    for state,part in joined.groupby(feature): assoc.append(dict(indicator=feature,state=bool(state),days=len(part),MAPE=float(part.MAPE.mean()),Acc=float(part.Acc.mean())))
pd.DataFrame(assoc).to_csv(R/'drift_error_association.csv',index=False)
# Format the table in Markdown with four decimal places while preserving the source results.
def mdtable(frame):
    cols=list(frame.columns); lines=['| '+' | '.join(cols)+' |','| '+' | '.join(['---']*len(cols))+' |']
    for row in frame.itertuples(index=False,name=None): lines.append('| '+' | '.join(f'{v:.4f}' if isinstance(v,float) else str(v) for v in row)+' |')
    return '\n'.join(lines)
blocks=['# Computed numerical evidence','Tables generated from experiment outputs.']
for title,file in [('2014 validation','validation.csv'),('2014 baselines','validation_baselines.csv'),('2015-2026 overall','overall_metrics.csv'),('Selected pair: development and later check','selected_reserved_check.csv'),('2014 feature ablation','validation_ablation.csv'),('Monthly CI widths','interval_width_summary.csv'),('Historical weekly analogues','live_week_analogues.csv')]: blocks.extend(['## '+title,mdtable(pd.read_csv(R/file))])
blocks.extend(['## Retraining counts',mdtable(logs.groupby(['strategy','task']).size().rename('count').reset_index())]); (R/'NUMERICAL_EVIDENCE.md').write_text('\n\n'.join(blocks)+'\n')
print(pd.DataFrame(selected).to_string(index=False))
