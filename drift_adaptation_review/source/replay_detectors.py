"""Re-fit only the frozen demand sentinel to verify detector evidence; no strategy search."""
import os
os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
from pathlib import Path
import sys,json
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
ROOT=Path('/Users/tangxinxin/Documents/ChatGPT/02-26t3/comp9417-group-project')
OUT=Path(__file__).resolve().parents[1]
DATA=Path('/Users/tangxinxin/研究生-本地/1-1专业课/26-T3-9417/group project/chatGPT/版本1-comp9417_project_kit/data/nem_weather_halfhourly_2010_2026.csv')
sys.path.insert(0,str(ROOT/'my_package'))
from model import features,demand_anchor
cfg=json.loads((ROOT/'results/selection.json').read_text())
df=pd.read_csv(DATA,index_col=0,parse_dates=True).sort_index()
x=features(df);days=(df.index-pd.Timedelta(minutes=30)).normalize()
y=df.nsw_demand.to_numpy();a=demand_anchor(x);valid=np.isfinite(x.to_numpy()).all(axis=1)
kw=dict(max_iter=120,max_leaf_nodes=cfg['best']['reg_tree']['param'],learning_rate=.08,l2_regularization=10,early_stopping=False,random_state=9417)
rows=[]
for training_last_year,start_year,end_year,label in [(2013,2014,2014,'validation_2010_2013_fit'),(2014,2015,2026,'frozen_2010_2014_fit')]:
 tr=valid&(days.year<=training_last_year);pr=(days.year>=start_year)&(days.year<=end_year)
 m=HistGradientBoostingRegressor(**kw).fit(x.loc[tr],(y-a)[tr])
 p=m.predict(x.loc[pr])+a[pr]
 daily=pd.Series(np.abs(y[pr]-p)/y[pr]*100,index=days[pr]).groupby(level=0).mean()
 for day,v in daily.items():rows.append({'day':day,'MAPE':v,'origin':label})
 print('Replayed',label,'training_rows',tr.sum(),'forecast_days',len(daily),flush=True)
out=pd.DataFrame(rows);out.to_csv(OUT/'verification/replayed_sentinel_daily.csv',index=False)
val=out[out.origin.str.startswith('validation')].set_index('day').MAPE
sim=out[out.origin.str.startswith('frozen')].set_index('day').MAPE
cut=float(val.rolling(28,min_periods=28).mean().quantile(.99))
stat=pd.concat([val,sim]).rolling(28,min_periods=28).mean().reindex(sim.index)
old=pd.read_csv(ROOT/'results/drift_daily.csv',parse_dates=['observed_day']).set_index('observed_day')
checks={'error_threshold_replayed':cut,'error_threshold_recorded':cfg['error_threshold'],'threshold_absolute_diff':abs(cut-cfg['error_threshold']),'max_error_stat_abs_diff':float(np.max(np.abs(stat-old.error_stat))),'alarm_mismatches':int(((stat>cut)!=old.error_alarm).sum()),'note':'Two sentinel fits only; no adaptation retraining or hyperparameter search rerun.'}
(OUT/'verification/sentinel_replay.json').write_text(json.dumps(checks,indent=2))
assert checks['threshold_absolute_diff']<1e-8
assert checks['max_error_stat_abs_diff']<1e-8
assert checks['alarm_mismatches']==0
print(json.dumps(checks,indent=2))
