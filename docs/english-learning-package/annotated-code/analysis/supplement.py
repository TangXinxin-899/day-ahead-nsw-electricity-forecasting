# Use only 2014 to evaluate feature ablation and probability threshold sensitivity. Also summarise the data and both baselines.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
"""Validation ablations and descriptive diagnostics; never tune on simulation years."""
from pathlib import Path
import sys,json
# Resolve the project root from the script location so it works from any current directory.
ROOT=Path(__file__).resolve().parents[1]; sys.path[:0]=[str(ROOT/'analysis'),str(ROOT/'my_package')]
from experiment import estimator
from model import features,demand_anchor
import numpy as np
import pandas as pd
from sklearn.metrics import balanced_accuracy_score
R=ROOT/'results'
# Read the released CSV and parse timestamps. Training and analysis use only course data.
df=pd.read_csv(ROOT/'data/nem_weather_halfhourly_2010_2026.csv',index_col=0,parse_dates=True)
x=features(df); day=(df.index-pd.Timedelta(minutes=30)).normalize(); anchor=demand_anchor(x)
threshold=pd.Series(day-pd.Timedelta(days=1),index=df.index).map(df.nsw_price.groupby(day).mean())
y=df.nsw_demand.to_numpy(); c=(df.nsw_price.to_numpy()>threshold.to_numpy()).astype(int)
valid=np.isfinite(x.to_numpy()).all(axis=1); tr=valid&(day.year<=2013); va=day.year==2014
cfg=json.loads((R/'selection.json').read_text()); rows=[]; thresholds=[]
# Handle regression (reg) and classification (clf) separately.
for task in ('reg','clf'):
    family=cfg['selected'][task]; param=cfg['best'][task+'_'+family]['param']
    for name,prefix in [('full',()),('without_weather',('syd','mel','bne')),('without_neighbour_markets',('qld','vic')),('without_calendar',('slot','year','weekday','weekend'))]:
        # Refit after removing features with the specified prefixes, so the model learns using the reduced set.
        columns=[n for n in x if not n.startswith(prefix)] if prefix else list(x.columns)
        m=estimator(task,family,param); m.fit(x.loc[tr,columns],(y-anchor if task=='reg' else c)[tr])
        p=m.predict(x.loc[va,columns]); score=float(np.mean(abs(y[va]-(p+anchor[va]))/y[va])*100) if task=='reg' else float(balanced_accuracy_score(c[va],p)*100)
        rows.append(dict(task=task,design=name,features=len(columns),validation_metric=score))
        if task=='clf' and name=='full':
            prob=m.predict_proba(x.loc[va,columns])[:,1]
            # Assess probability threshold sensitivity on 2014 only and keep this analysis separate from deployed threshold selection.
            for t in (.35,.45,.5,.55,.65):
                pred=prob>=t; thresholds.append(dict(threshold=t,Acc=float(np.mean(c[va]==pred)*100),BalAcc=float(balanced_accuracy_score(c[va],pred)*100)))
pd.DataFrame(rows).to_csv(R/'validation_ablation.csv',index=False)
pd.DataFrame(thresholds).to_csv(R/'classification_threshold_sensitivity.csv',index=False)
df.describe(percentiles=[.01,.5,.99]).to_csv(R/'data_summary.csv')
# Annual summaries include demand and price levels, variability, the negative-price share and the positive-class share.
annual=df.groupby(day.year).agg({'nsw_demand':['mean','std','min','max'],'nsw_price':['mean','std','min','max']})
annual.columns=['_'.join(t) for t in annual.columns]; annual['negative_price_share']=df.nsw_price.lt(0).groupby(day.year).mean(); annual['positive_class_share']=pd.Series(c,index=day).groupby(day.year).mean(); annual.to_csv(R/'annual_data_summary.csv')
# Both official baselines in Stage 1 validation, using the same previous-day threshold.
base=[]
# Both baselines use the previous day's mean-price threshold and the same slot from yesterday or last week.
for lag in (1,7):
    p=df.nsw_demand.shift(48*lag).to_numpy()[va]; cp=df.nsw_price.shift(48*lag).to_numpy()[va]>threshold.to_numpy()[va]
    base.append(dict(lag=lag,MAPE=float(np.mean(abs(y[va]-p)/y[va])*100),MAE=float(np.mean(abs(y[va]-p))),Acc=float(np.mean(cp==c[va])*100),BalAcc=float(balanced_accuracy_score(c[va],cp)*100)))
pd.DataFrame(base).to_csv(R/'validation_baselines.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False))
