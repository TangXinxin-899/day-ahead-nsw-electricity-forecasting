"""Leakage-safe shared day-ahead feature builder and stateless marking interface."""
from pathlib import Path
import pickle
import numpy as np
import pandas as pd

MARKET = ['nsw_demand','nsw_price','qld_demand','qld_price','vic_demand','vic_price']
WEATHER = [f'{c}_{v}' for c in ('syd','mel','bne') for v in ('temp','rh','cloud','solar')]

def features(df):
    """All market features are shifted by >=48 intervals; weather is known by rule.

    Complete, regular half-hour rows are required. No fitted preprocessing here.
    28 days of history suffice, both in offline training and online inference.
    """
    start = df.index - pd.Timedelta(minutes=30)
    slot = start.hour * 2 + start.minute // 30
    x = pd.DataFrame(index=df.index)
    for k in (1,2,3):
        x[f'slot_sin{k}'] = np.sin(2*np.pi*k*slot/48)
        x[f'slot_cos{k}'] = np.cos(2*np.pi*k*slot/48)
    for k in (1,2):
        x[f'year_sin{k}'] = np.sin(2*np.pi*k*start.dayofyear/365.25)
        x[f'year_cos{k}'] = np.cos(2*np.pi*k*start.dayofyear/365.25)
    for d in range(7):
        x[f'weekday_{d}'] = (start.dayofweek == d).astype(float)
    for c in WEATHER:
        x[c] = df[c].to_numpy()
    for c in MARKET:
        v = df[c]
        for lag in (1,2,7,14):
            z = v.shift(48*lag)
            x[f'{c}_lag{lag}'] = np.arcsinh(z/100) if 'price' in c else z
        # Mean over past seven *same slots*, never a future slot of target day.
        a = pd.concat([v.shift(48*j) for j in range(1,8)],axis=1).mean(axis=1)
        x[f'{c}_slotmean7'] = np.arcsinh(a/100) if 'price' in c else a
    day = start.normalize()
    daily = df[MARKET].groupby(day).mean()
    for c in MARKET:
        z = pd.Series(day-pd.Timedelta(days=1),index=df.index).map(daily[c])
        x[f'{c}_prevdaymean'] = np.arcsinh(z/100) if 'price' in c else z
    threshold = pd.Series(day-pd.Timedelta(days=1),index=df.index).map(daily.nsw_price)
    for lag in (1,2,7):
        x[f'price_margin{lag}'] = np.arcsinh((df.nsw_price.shift(48*lag)-threshold)/100)
    for c in ('syd','mel','bne'):
        x[f'{c}_heat'] = np.maximum(df[f'{c}_temp']-22,0)**2
        x[f'{c}_cold'] = np.maximum(16-df[f'{c}_temp'],0)**2
        x[f'{c}_temp_change'] = df[f'{c}_temp']-df[f'{c}_temp'].shift(48)
    x['weekend_sin'] = (start.dayofweek>=5)*x.slot_sin1
    x['weekend_cos'] = (start.dayofweek>=5)*x.slot_cos1
    return x.astype('float32')

def demand_anchor(x):
    return .5*(x.nsw_demand_lag1.to_numpy()+x.nsw_demand_lag7.to_numpy())

class Forecaster:
    def __init__(self, artifact_dir: str):
        with open(Path(artifact_dir)/'models.pkl','rb') as f:
            self.bundle = pickle.load(f)

    def predict(self, history: pd.DataFrame, weather_next: pd.DataFrame) -> pd.DataFrame:
        if len(weather_next)!=48:
            raise ValueError('Expected exactly 48 forecast intervals')
        # Input history is immutable. Only weather is added for tomorrow.
        tail = history.iloc[-28*48:].copy()
        future = weather_next.reindex(columns=tail.columns)
        combined = pd.concat([tail,future])
        x = features(combined).iloc[-48:]
        if not np.isfinite(x.to_numpy()).all():
            raise ValueError('Non-finite features or insufficient regular history')
        demand = self.bundle['reg'].predict(x)+demand_anchor(x)
        price = self.bundle['clf'].predict_proba(x)[:,1] >= self.bundle['threshold']
        return pd.DataFrame({'nsw_demand_mw':np.clip(demand,0,20000).astype(float),
                             'nsw_price_up':price.astype(int)},index=weather_next.index)
