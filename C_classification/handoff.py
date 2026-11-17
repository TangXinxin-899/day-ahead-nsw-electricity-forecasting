"""Classification-only integration adapter. The team supplies its features function."""

import numpy as np
import pandas as pd


def predict_price_up(bundle, history, weather_next, features):
    if len(weather_next) != 48 or len(history) < 28 * 48:
        raise ValueError('Expected 48 forecast intervals and at least 28 days of history.')
    tail = history.iloc[-28 * 48:]
    future = weather_next.reindex(columns=tail.columns)
    x = features(pd.concat([tail, future])).iloc[-48:].loc[:, bundle['columns']]
    if not x.index.equals(weather_next.index) or not np.isfinite(x.to_numpy()).all():
        raise ValueError('Unexpected forecast index or non-finite feature values.')
    model = bundle['clf']
    positive = np.flatnonzero(model.classes_ == 1)
    if len(positive) != 1:
        raise ValueError('Positive class missing from trained model.')
    probability = model.predict_proba(x)[:, positive[0]]
    return pd.Series((probability >= bundle['threshold']).astype(int),
                     index=weather_next.index, name='nsw_price_up')
