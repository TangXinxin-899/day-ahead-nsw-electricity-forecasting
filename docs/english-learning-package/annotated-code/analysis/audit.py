# Audit feature parity, future-market isolation, day boundaries, output validity, input immutability and retraining budgets.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
"""Meaningful invariants: causal parity, future-market masking, official validation."""
from pathlib import Path
import sys,json,time
# Resolve the project root from the script location so it works from any current directory.
ROOT=Path(__file__).resolve().parents[1]
# Add the project directory to the import path to reuse the course harness or shared features.
sys.path[:0]=[str(ROOT/'my_package'),str(ROOT/'harness')]
import numpy as np
import pandas as pd
from model import features,Forecaster,WEATHER
from run_day import validate
from dayahead import market_day,make_inputs,baseline,targets

# Audit feature parity, future-market isolation, day boundaries, output validity, input immutability and retraining budgets.
def main():
    # Read the released CSV and parse timestamps. Training and analysis use only course data.
    df=pd.read_csv(ROOT/'data/nem_weather_halfhourly_2010_2026.csv',index_col=0,parse_dates=True)
    full=features(df); md=market_day(df.index)
    for date in ['2014-01-01','2020-02-29','2026-10-31']:
        h,w=make_inputs(df,date)
        online=features(pd.concat([h.iloc[-28*48:],w.reindex(columns=h.columns)])).iloc[-48:]
        # Require exact equality between online features, offline features and features with future values masked.
        np.testing.assert_allclose(online,full.loc[w.index],rtol=0,atol=0)
        # Replace market data from the target day onward with sentinel values. Changed target features would reveal future dependence.
        altered=df.copy(); altered.loc[md>=pd.Timestamp(date),['nsw_demand','nsw_price','vic_demand','vic_price','qld_demand','qld_price']]=99999
        # Require exact equality between online features, offline features and features with future values masked.
        np.testing.assert_allclose(features(altered).loc[w.index],full.loc[w.index],rtol=0,atol=0)
        assert h.index[-1]==pd.Timestamp(date)
    f=Forecaster(str(ROOT/'my_package/artifacts'))
    h,w=make_inputs(df,'2026-10-31'); t=time.perf_counter(); pred=f.predict(h,w); elapsed=time.perf_counter()-t
    _,error=validate(pred,w.index); assert error is None,error
    # Repeated predictions are deterministic and history is not mutated.
    # Verify that repeated predictions agree and that the original history stays unchanged.
    h_before=h.copy(); pd.testing.assert_frame_equal(f.predict(h,w),pred); pd.testing.assert_frame_equal(h,h_before)
    logs=pd.read_csv(ROOT/'results/retraining_log.csv')
    # Check the six-retrain limit for each strategy and task.
    assert logs.groupby(['strategy','task']).size().max()<=6
    assert (pd.to_datetime(logs.training_last_day)<pd.to_datetime(logs.effective_day)).all()
    result={'causal_feature_parity':'PASS','future_market_invariance':'PASS','day_boundary':'PASS','official_output_validation':'PASS','deterministic_no_mutation':'PASS','retraining_budget_timing':'PASS','predict_seconds':elapsed,'artifact_bytes':sum(p.stat().st_size for p in (ROOT/'my_package/artifacts').iterdir())}
    (ROOT/'results/audit.json').write_text(json.dumps(result,indent=2)); print(json.dumps(result,indent=2))
# Run this entry point only when the file is executed as a script.
if __name__=='__main__': main()
