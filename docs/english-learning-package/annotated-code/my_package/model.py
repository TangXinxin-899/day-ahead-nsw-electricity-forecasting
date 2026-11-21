# Share feature logic across training, offline simulation and grading. Inference reads artifacts and carries no state across days.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
"""Leakage-safe shared day-ahead feature builder and stateless marking interface."""
from pathlib import Path
import pickle
import numpy as np
import pandas as pd

# Use six market columns covering demand and price in three states. Only historical values are allowed as features.
MARKET = ['nsw_demand','nsw_price','qld_demand','qld_price','vic_demand','vic_price']
# The 12 weather columns cover four variables in each of three cities and are allowed for the target day.
WEATHER = [f'{c}_{v}' for c in ('syd','mel','bne') for v in ('temp','rh','cloud','solar')]

# Build features per target slot using at least a one-day market lag and allowed target-day weather. Any fitted preprocessing belongs elsewhere.
def features(df):
    """All market features are shifted by >=48 intervals; weather is known by rule.

    Complete, regular half-hour rows are required. No fitted preprocessing here.
    28 days of history suffice, both in offline training and online inference.
    """
    # Use interval start times for slot, weekday and day-of-year features so midnight is assigned correctly.
    start = df.index - pd.Timedelta(minutes=30)
    # Encode the half-hour slot as 0 through 47.
    slot = start.hour * 2 + start.minute // 30
    x = pd.DataFrame(index=df.index)
    # Use three daily harmonics, or six columns, to represent smooth intraday cycles.
    for k in (1,2,3):
        x[f'slot_sin{k}'] = np.sin(2*np.pi*k*slot/48)
        x[f'slot_cos{k}'] = np.cos(2*np.pi*k*slot/48)
    # Use two annual harmonics, or four columns, to represent seasonality.
    for k in (1,2):
        x[f'year_sin{k}'] = np.sin(2*np.pi*k*start.dayofyear/365.25)
        x[f'year_cos{k}'] = np.cos(2*np.pi*k*start.dayofyear/365.25)
    # One-hot encode the seven weekdays so Sunday and Monday are not treated as distant numerical codes.
    for d in range(7):
        x[f'weekday_{d}'] = (start.dayofweek == d).astype(float)
    # Keep all 12 target-slot weather columns.
    for c in WEATHER:
        x[c] = df[c].to_numpy()
    # Build lagged and aggregated demand and price features for each state.
    for c in MARKET:
        v = df[c]
        # Shift by 48 rows per lag day to use the same half-hour slot from an earlier day.
        for lag in (1,2,7,14):
            # Apply arcsinh to prices to compress extremes while preserving signs. Demand remains on its original scale.
            z = v.shift(48*lag)
            x[f'{c}_lag{lag}'] = np.arcsinh(z/100) if 'price' in c else z
        # Mean over past seven *same slots*, never a future slot of target day.
        # Average over the corresponding slot on the previous seven days.
        a = pd.concat([v.shift(48*j) for j in range(1,8)],axis=1).mean(axis=1)
        x[f'{c}_slotmean7'] = np.arcsinh(a/100) if 'price' in c else a
    # The interval start date determines the market day.
    day = start.normalize()
    # Compute market-day means first, then join each row to the previous market day's mean.
    daily = df[MARKET].groupby(day).mean()
    # Build lagged and aggregated demand and price features for each state.
    for c in MARKET:
        # Map each target row to statistics from the previous completed day and apply arcsinh to price means.
        z = pd.Series(day-pd.Timedelta(days=1),index=df.index).map(daily[c])
        x[f'{c}_prevdaymean'] = np.arcsinh(z/100) if 'price' in c else z
    # Use the previous market day's mean NSW price as the shared label threshold.
    threshold = pd.Series(day-pd.Timedelta(days=1),index=df.index).map(daily.nsw_price)
    # Compute three same-slot historical price margins relative to the current label threshold, then apply arcsinh.
    for lag in (1,2,7):
        x[f'price_margin{lag}'] = np.arcsinh((df.nsw_price.shift(48*lag)-threshold)/100)
    # Add nonlinear heating and cooling terms and the change from yesterday's same-slot temperature, for nine columns across three cities.
    for c in ('syd','mel','bne'):
        x[f'{c}_heat'] = np.maximum(df[f'{c}_temp']-22,0)**2
        x[f'{c}_cold'] = np.maximum(16-df[f'{c}_temp'],0)**2
        x[f'{c}_temp_change'] = df[f'{c}_temp']-df[f'{c}_temp'].shift(48)
    # Interact the weekend indicator with the first daily harmonic to allow a different weekend profile.
    x['weekend_sin'] = (start.dayofweek>=5)*x.slot_sin1
    x['weekend_cos'] = (start.dayofweek>=5)*x.slot_cos1
    # Convert to float32. Exclude the first 14 days from training because the longest lag is unavailable.
    return x.astype('float32')

# Use the equal mean of yesterday's and last week's same-slot demand as the anchor. The regressor learns deviations from it.
def demand_anchor(x):
    return .5*(x.nsw_demand_lag1.to_numpy()+x.nsw_demand_lag7.to_numpy())

# Keep the class name Forecaster as required by the grader.
class Forecaster:
    # Initialise by loading saved artifacts from artifact_dir within 60 seconds. Training belongs offline.
    def __init__(self, artifact_dir: str):
        # Load the fitted regressor, classifier and probability threshold for inference.
        with open(Path(artifact_dir)/'models.pkl','rb') as f:
            self.bundle = pickle.load(f)

    # Predict all 48 next-day slots within 20 seconds and return exactly the weather_next index.
    def predict(self, history: pd.DataFrame, weather_next: pd.DataFrame) -> pd.DataFrame:
        # Require exactly 48 slots for the next day.
        if len(weather_next)!=48:
            raise ValueError('Expected exactly 48 forecast intervals')
        # Input history is immutable. Only weather is added for tomorrow.
        # Copy just the last 28 days to bound work and preserve the caller's history.
        tail = history.iloc[-28*48:].copy()
        # Align weather to the history columns and leave next-day market values as NaN.
        future = weather_next.reindex(columns=tail.columns)
        # Concatenate historical data and weather-only future rows, then use the same features as training.
        combined = pd.concat([tail,future])
        # Pass only the final 48 target-day rows to the models.
        x = features(combined).iloc[-48:]
        # Raise an error on NaN or infinity, which indicates inadequate history or invalid input.
        if not np.isfinite(x.to_numpy()).all():
            raise ValueError('Non-finite features or insufficient regular history')
        # Add the predicted residual to the anchor to obtain the demand forecast in MW.
        demand = self.bundle['reg'].predict(x)+demand_anchor(x)
        # Apply the saved 0.5 cutoff to class-1 probability. The previous day's mean price defines the observed label separately.
        price = self.bundle['clf'].predict_proba(x)[:,1] >= self.bundle['threshold']
        # Clip demand to the grader's 0–20,000 MW range, convert labels to integers and preserve the index.
        return pd.DataFrame({'nsw_demand_mw':np.clip(demand,0,20000).astype(float),
                             'nsw_price_up':price.astype(int)},index=weather_next.index)
