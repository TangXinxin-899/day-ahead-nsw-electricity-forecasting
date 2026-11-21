# Notebook original cell 1
# Example code from the official starter notebook, with its original calculations preserved.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# Add the project directory to the import path to reuse the course harness or shared features.
sys.path.insert(0, "harness")
import dayahead as da          # the same helpers the marking runner uses

df = da.load_dataset("data/nem_weather_halfhourly_2010_2026.csv")
print(df.shape, df.index.min(), "to", df.index.max())
df.head()


# Notebook original cell 3
# Example code from the official starter notebook, with its original calculations preserved.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
df["day"] = da.market_day(df.index)
df["period"] = ((df.index - pd.Timedelta("30min")).hour * 2
                + (df.index - pd.Timedelta("30min")).minute // 30)   # 0..47
df[["day", "period", "nsw_demand", "nsw_price"]].iloc[44:52]


# Notebook original cell 5
# Example code from the official starter notebook, with its original calculations preserved.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
year = df.index.year
noon = df["period"].isin([23, 24, 25, 26])      # 11:30-13:30
evening = df["period"].isin([37, 38, 39])       # 18:30-20:00
summary = pd.DataFrame({
    "midday demand (MW)": df.loc[noon, "nsw_demand"].groupby(year[noon]).mean(),
    "evening demand (MW)": df.loc[evening, "nsw_demand"].groupby(year[evening]).mean(),
    "negative-price share (%)": (df["nsw_price"] < 0).groupby(year).mean() * 100,
}).round(1)
ax = summary[["midday demand (MW)", "evening demand (MW)"]].plot(marker="o", figsize=(9, 4))
ax.set_ylabel("NSW demand (MW)"); ax.set_title("Average NSW demand by year")
plt.show()
summary


# Notebook original cell 7
# Example code from the official starter notebook, with its original calculations preserved.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
daily_price_mean = df.groupby("day")["nsw_price"].transform("mean")
t = pd.DataFrame(index=df.index)
t["day"], t["period"] = df["day"], df["period"]
t["y_demand"] = df["nsw_demand"]
t["y_up"] = (df["nsw_price"] > daily_price_mean.shift(48)).astype(int)
t["demand_lag1"] = df["nsw_demand"].shift(48)         # same half-hour yesterday
t["demand_lag7"] = df["nsw_demand"].shift(48 * 7)     # same half-hour last week
t["up_lag1"] = (df["nsw_price"].shift(48) > daily_price_mean.shift(48)).astype(int)
t["up_lag7"] = (df["nsw_price"].shift(48 * 7) > daily_price_mean.shift(48)).astype(int)  # vs day D mean
for c in da.WEATHER_COLS:
    t[c] = df[c]                                      # weather of D+1 itself (allowed)
t = t.iloc[48 * 7:].dropna()
t["year"] = t["day"].dt.year
t.head()


# Notebook original cell 9
# Example code from the official starter notebook, with its original calculations preserved.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
# Group by market year and use the official demand MAPE and price balanced accuracy.
def yearly(t, pred_demand, pred_up):
    g = t.assign(pd_=pred_demand, pu_=pred_up).groupby("year")
    return pd.DataFrame({
        "MAPE (%)": g.apply(lambda x: da.mape(x.y_demand, x.pd_)),
        "balanced acc. (%)": g.apply(lambda x: da.balanced_accuracy(x.y_up, x.pu_)),
    }).round(2)

base1 = yearly(t, t.demand_lag1, t.up_lag1)
base7 = yearly(t, t.demand_lag7, t.up_lag7)
pd.concat({"same half-hour yesterday": base1, "same half-hour last week": base7}, axis=1)


# Notebook original cell 11
# Example code from the official starter notebook, with its original calculations preserved.
# Learning annotations preserve the original identifiers, docstrings and runtime messages.
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

feats = ["demand_lag1", "demand_lag7", "syd_temp", "syd_solar", "period"]
X = t[feats].assign(sin_p=np.sin(2 * np.pi * t.period / 48), cos_p=np.cos(2 * np.pi * t.period / 48))
train, valid = t.year <= 2013, t.year == 2014
model = make_pipeline(StandardScaler(), Ridge()).fit(X[train], t.y_demand[train])
print(f"Validation (2014) MAPE: {da.mape(t.y_demand[valid], model.predict(X[valid])):.2f}%")

frozen = yearly(t, model.predict(X), t.up_lag1)["MAPE (%)"]
ax = pd.DataFrame({"ridge, frozen after 2013": frozen, "same half-hour yesterday": base1["MAPE (%)"]}
                  ).loc[2014:].plot(marker="o", figsize=(9, 4))
ax.set_ylabel("MAPE (%)"); ax.set_title("Day-ahead NSW demand error by year")
plt.show()
