"""Reproduce final artifacts from the released CSV; fixed configuration and seed.

Run with Python 3.11 and the course-pinned dependencies:
    python my_package/train.py data/nem_weather_halfhourly_2010_2026.csv
"""
import os
os.environ.setdefault('OMP_NUM_THREADS','2')
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
from pathlib import Path
import argparse,json,pickle,hashlib,platform
import numpy as np
import pandas as pd
import sklearn
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.ensemble import HistGradientBoostingRegressor,HistGradientBoostingClassifier
from model import features,demand_anchor


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('csv'); args=ap.parse_args()
    here=Path(__file__).resolve().parent
    config=json.loads((here/'training_config.json').read_text())
    df=pd.read_csv(args.csv,index_col=0,parse_dates=True).sort_index()
    if df.isna().any().any() or not df.index.is_unique or not (df.index.to_series().diff().iloc[1:]==pd.Timedelta(minutes=30)).all():
        raise ValueError('Expected complete regular released data')
    x=features(df); day=(df.index-pd.Timedelta(minutes=30)).normalize()
    previous=pd.Series(day-pd.Timedelta(days=1),index=df.index).map(df.nsw_price.groupby(day).mean())
    targets={'reg':df.nsw_demand.to_numpy()-demand_anchor(x),'clf':(df.nsw_price.to_numpy()>previous.to_numpy()).astype(int)}
    bundle={'threshold':config['threshold']}; masks={}
    for task in ('reg','clf'):
        mask=np.isfinite(x.to_numpy()).all(axis=1)
        if 'sliding' in config['final_strategy'][task]:
            mask &= day >= day.max()+pd.Timedelta(days=1)-pd.DateOffset(years=3)
        family=config['selected'][task]; param=config['best'][task+'_'+family]['param']
        if family=='linear':
            m=make_pipeline(StandardScaler(),Ridge(alpha=param)) if task=='reg' else make_pipeline(StandardScaler(),LogisticRegression(C=param,max_iter=400,random_state=config['seed']))
        else:
            kw=dict(max_iter=120,max_leaf_nodes=int(param),learning_rate=.08,l2_regularization=10,early_stopping=False,random_state=config['seed'])
            m=HistGradientBoostingRegressor(**kw) if task=='reg' else HistGradientBoostingClassifier(**kw)
        m.fit(x.loc[mask],targets[task][mask]); bundle[task]=m
        masks[task]={'first_day':str(day[mask].min().date()),'last_day':str(day[mask].max().date()),'rows':int(mask.sum())}
    out=here/'artifacts'; out.mkdir(exist_ok=True)
    with open(out/'models.pkl','wb') as f: pickle.dump(bundle,f,protocol=4)
    manifest={'data_sha256':hashlib.sha256(Path(args.csv).read_bytes()).hexdigest(),'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__,'training':masks,'config':config}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps(manifest,indent=2))

if __name__=='__main__': main()
