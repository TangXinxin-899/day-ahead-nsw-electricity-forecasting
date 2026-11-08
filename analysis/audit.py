"""Meaningful invariants: causal parity, future-market masking, official validation."""
from pathlib import Path
import sys,json,time
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'my_package'),str(ROOT/'harness')]
import numpy as np
import pandas as pd
from model import features,Forecaster,WEATHER
from run_day import validate
from dayahead import market_day,make_inputs,baseline,targets

def main():
    df=pd.read_csv(ROOT/'data/nem_weather_halfhourly_2010_2026.csv',index_col=0,parse_dates=True)
    full=features(df); md=market_day(df.index)
    for date in ['2014-01-01','2020-02-29','2026-10-31']:
        h,w=make_inputs(df,date)
        online=features(pd.concat([h.iloc[-28*48:],w.reindex(columns=h.columns)])).iloc[-48:]
        np.testing.assert_allclose(online,full.loc[w.index],rtol=0,atol=0)
        altered=df.copy(); altered.loc[md>=pd.Timestamp(date),['nsw_demand','nsw_price','vic_demand','vic_price','qld_demand','qld_price']]=99999
        np.testing.assert_allclose(features(altered).loc[w.index],full.loc[w.index],rtol=0,atol=0)
        assert h.index[-1]==pd.Timestamp(date)
    f=Forecaster(str(ROOT/'my_package/artifacts'))
    h,w=make_inputs(df,'2026-10-31'); t=time.perf_counter(); pred=f.predict(h,w); elapsed=time.perf_counter()-t
    _,error=validate(pred,w.index); assert error is None,error
    # Repeated predictions are deterministic and history is not mutated.
    h_before=h.copy(); pd.testing.assert_frame_equal(f.predict(h,w),pred); pd.testing.assert_frame_equal(h,h_before)
    logs=pd.read_csv(ROOT/'results/retraining_log.csv')
    assert logs.groupby(['strategy','task']).size().max()<=6
    assert (pd.to_datetime(logs.training_last_day)<pd.to_datetime(logs.effective_day)).all()
    result={'causal_feature_parity':'PASS','future_market_invariance':'PASS','day_boundary':'PASS','official_output_validation':'PASS','deterministic_no_mutation':'PASS','retraining_budget_timing':'PASS','predict_seconds':elapsed,'artifact_bytes':sum(p.stat().st_size for p in (ROOT/'my_package/artifacts').iterdir())}
    (ROOT/'results/audit.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
if __name__=='__main__': main()
