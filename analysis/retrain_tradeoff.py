"""Retraining-count trade-off for the selected models under periodic expanding windows.

Reuses the 2014 selection in results/selection.json and writes new files only.
Usage: python analysis/retrain_tradeoff.py [path/to/nem_weather_halfhourly_2010_2026.csv]
"""
import os
os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/comp9417-mpl')
import sys,json,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'my_package')); sys.path.insert(0,str(ROOT/'analysis'))
from model import features,demand_anchor
from experiment import estimator,metrics,SEED
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=ROOT/'results'; FIG=R/'figures'

def run(path):
    t0=time.time()
    df=pd.read_csv(path,index_col=0,parse_dates=True).sort_index()
    x=features(df); day=(df.index-pd.Timedelta(minutes=30)).normalize()
    threshold=pd.Series(day-pd.Timedelta(days=1),index=df.index).map(df.nsw_price.groupby(day).mean())
    c=(df.nsw_price.to_numpy()>threshold.to_numpy()).astype(int)
    y=df.nsw_demand.to_numpy(); anchor=demand_anchor(x)
    valid=np.isfinite(x.to_numpy()).all(axis=1); sim=day.year>=2015
    sel=json.loads((R/'selection.json').read_text()); selected=sel['selected']; best=sel['best']
    days=pd.DatetimeIndex(sorted(day[sim].unique()))
    sim_idx=np.flatnonzero(sim); X=x.iloc[sim_idx]; Y=y[sim]; C=c[sim]; A=anchor[sim]; simday=day[sim]
    def fit(mask):
        out={}
        for task in ('reg','clf'):
            fam=selected[task]; m=estimator(task,fam,best[task+'_'+fam]['param'])
            m.fit(x.loc[mask],(y-anchor if task=='reg' else c)[mask]); out[task]=m
        return out
    # An expanding-window fit depends only on its effective day, so fits are shared across schedules.
    cache={None:fit(valid&(day.year<=2014))}
    # k retrains spread evenly over Jan 2015-Oct 2026, each taking effect on 1 January.
    span=(days[-1]-pd.Timestamp('2015-01-01')).days/365.25
    even=lambda k:[pd.Timestamp(f'{round(2015+i*span/(k+1))}-01-01') for i in range(1,k+1)]
    schedules={f'expanding_{k}':even(k) for k in (0,1,2,3,4,6)}
    schedules['expanding_biennial']=[pd.Timestamp(f'{yr}-01-01') for yr in range(2016,2027,2)]
    predictions={}; log=[]
    for name,dates in schedules.items():
        out_r=np.empty(len(Y)); out_c=np.empty(len(C),dtype=int)
        starts=[None]+dates; ends=dates+[days[-1]+pd.Timedelta(days=1)]; begin=days[0]
        for start,end in zip(starts,ends):
            if start not in cache:
                cache[start]=fit(valid&(day<start)); print('retrain',start.date(),flush=True)
            if start is not None:
                begin=start
                for task in ('reg','clf'):
                    log.append(dict(schedule=name,task=task,effective_day=str(start.date()),training_last_day=str((start-pd.Timedelta(days=1)).date()),n_train=int((valid&(day<start)).sum())))
            m=(simday>=begin)&(simday<end)
            out_r[m]=cache[start]['reg'].predict(X.loc[m])+A[m]; out_c[m]=cache[start]['clf'].predict(X.loc[m])
        predictions[name]=(out_r,out_c)
    pd.DataFrame(log).to_csv(R/'retrain_tradeoff_log.csv',index=False)
    # Paired day-block bootstrap of each schedule minus the selected biennial schedule.
    def daily(r,p):
        ape=(abs(Y-r)/Y*100).reshape(-1,48); ok=(C==p).reshape(-1,48); pos=C.reshape(-1,48)==1
        return ape.mean(axis=1),np.stack([pos.sum(1),(ok&pos).sum(1),(~pos).sum(1),(ok&~pos).sum(1)],axis=1)
    def balacc(counts):
        return 50*(counts[...,1]/counts[...,0]+counts[...,3]/counts[...,2])
    ref_ape,ref_counts=daily(*predictions['expanding_biennial'])
    periods={'development_2015_2024':days.year<=2024,'reserved_2025_2026':days.year>=2025,'full_2015_2026':np.ones(len(days),bool)}
    rng=np.random.default_rng(SEED); draws={p:rng.integers(0,int(m.sum()),(1000,int(m.sum()))) for p,m in periods.items()}
    rows=[]
    for name,(r,p) in predictions.items():
        ape,counts=daily(r,p)
        for period,dm in periods.items():
            hm=np.repeat(dm,48); row=dict(schedule=name,retrains=len(schedules[name]),effective_days=' '.join(str(d.year) for d in schedules[name]),period=period,days=int(dm.sum()),**metrics(Y[hm],r[hm],C[hm],p[hm]))
            d_ape=(ape-ref_ape)[dm][draws[period]].mean(axis=1)
            d_bal=balacc(counts[dm][draws[period]].sum(axis=1))-balacc(ref_counts[dm][draws[period]].sum(axis=1))
            row.update(MAPE_diff=float((ape-ref_ape)[dm].mean()),MAPE_diff_lo=float(np.percentile(d_ape,2.5)),MAPE_diff_hi=float(np.percentile(d_ape,97.5)),
                       BalAcc_diff=float(balacc(counts[dm].sum(0))-balacc(ref_counts[dm].sum(0))),BalAcc_diff_lo=float(np.percentile(d_bal,2.5)),BalAcc_diff_hi=float(np.percentile(d_bal,97.5)))
            rows.append(row)
    table=pd.DataFrame(rows); table.to_csv(R/'retrain_tradeoff.csv',index=False)
    fig,axs=plt.subplots(1,2,figsize=(10,3.8))
    even_rows=table[table.schedule!='expanding_biennial']; bi=table[table.schedule=='expanding_biennial']
    for ax,metric,label in zip(axs,['MAPE','BalAcc'],['Demand MAPE (%)','Price balanced accuracy (%)']):
        for period,style in [('development_2015_2024','o-'),('reserved_2025_2026','s--')]:
            t=even_rows[even_rows.period==period].sort_values('retrains')
            line,=ax.plot(t.retrains,t[metric],style,label=period.replace('_',' ',1).replace('_','–'))
            b=bi[bi.period==period]; ax.plot(b.retrains,b[metric],'*',ms=12,color=line.get_color())
        ax.set_xlabel('Retrains per task, Jan 2015–Oct 2026 (count)'); ax.set_ylabel(label); ax.set_xticks([0,1,2,3,4,6])
    axs[0].legend(title='Evaluation period (star: selected biennial schedule)',fontsize=8,title_fontsize=8)
    fig.tight_layout(); fig.savefig(FIG/'10_retrain_tradeoff.png',bbox_inches='tight'); plt.close(fig)
    print(table[['schedule','retrains','effective_days','period','MAPE','BalAcc','MAPE_diff','MAPE_diff_lo','MAPE_diff_hi','BalAcc_diff','BalAcc_diff_lo','BalAcc_diff_hi']].round(3).to_string(index=False))
    print('elapsed',round(time.time()-t0,1),flush=True)

if __name__=='__main__': run(Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'data/nem_weather_halfhourly_2010_2026.csv')
