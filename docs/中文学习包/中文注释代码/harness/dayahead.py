# 中文学习注释版：课程权威定义：市场日、输入、真实标签、两个基线、四项指标。学生实验需与此对齐。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""Shared helpers for the day-ahead task: day boundaries, inputs, targets, baselines, metrics.

Day convention: each timestamp marks the END of a half-hour interval (market time,
AEST, UTC+10, no daylight saving). Day D therefore consists of the 48 intervals
stamped D 00:30, D 01:00, ..., D 23:30 and (D+1) 00:00.
"""
import numpy as np
import pandas as pd

MARKET_COLS = ["nsw_demand", "nsw_price", "qld_demand", "qld_price", "vic_demand", "vic_price"]
WEATHER_COLS = [f"{c}_{v}" for c in ("syd", "mel", "bne") for v in ("temp", "rh", "cloud", "solar")]
N_PERIODS = 48


# 中文说明：解析 timestamp 为索引并按时间排序。
def load_dataset(path):
    df = pd.read_csv(path, parse_dates=["timestamp"], index_col="timestamp")
    return df.sort_index()


# 中文说明：时间戳先减 30 分钟，再取日期，午夜结束区间因此归入前一天。
def market_day(index):
    """Calendar day each interval belongs to (interval start date)."""
    return (index - pd.Timedelta("30min")).normalize()


# 中文说明：统计每市场日行数，只返回恰有 48 行的日子。
def complete_days(df):
    days = market_day(df.index)
    counts = pd.Series(1, index=df.index).groupby(days).sum()
    return list(counts[counts == N_PERIODS].index)


# 中文说明：切出严格早于目标市场日的历史，并只提供目标日天气列。
def make_inputs(df, target_day):
    """Inputs exactly as the marking runner builds them for predicting target_day."""
    target_day = pd.Timestamp(target_day)
    days = market_day(df.index)
    history = df[days < target_day]
    weather_next = df.loc[days == target_day, WEATHER_COLS]
    return history, weather_next


# 中文说明：构造目标日需求及电价标签；价格严格大于前一市场日均价才标 1。
def targets(df, target_day):
    """True demand and price direction for target_day."""
    target_day = pd.Timestamp(target_day)
    days = market_day(df.index)
    today = df[days == target_day]
    prev_mean = df.loc[days == target_day - pd.Timedelta("1D"), "nsw_price"].mean()
    return pd.DataFrame({"nsw_demand_mw": today["nsw_demand"],
                         "nsw_price_up": (today["nsw_price"] > prev_mean).astype(int)})


# 中文说明：lag_days=1/7 分别取昨天/上周同槽；价格都与最近完整日均价比较。
def baseline(history, weather_next, lag_days=1):
    """Same half-hour lag_days before the target day (day D for lag 1, day D-6 for lag 7).

    Demand: that half-hour's demand. Price direction: 1 if that half-hour's price is above
    the mean price of day D (the same threshold as the target)."""
    days = market_day(history.index)
    last_day = days.max()
    src_day = last_day - pd.Timedelta(f"{lag_days - 1}D")
    src = history[days == src_day]
    threshold = history.loc[days == last_day, "nsw_price"].mean()
    up = (src["nsw_price"] > threshold).astype(int).to_numpy()
    return pd.DataFrame({"nsw_demand_mw": src["nsw_demand"].to_numpy(), "nsw_price_up": up},
                        index=weather_next.index)


# 中文说明：需求绝对百分比误差均值，单位 %；本数据需求不接近零。
def mape(y, yhat):
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    return float(np.mean(np.abs(y - yhat) / np.abs(y)) * 100)


# 中文说明：需求绝对误差均值，单位 MW。
def mae(y, yhat):
    return float(np.mean(np.abs(np.asarray(y, float) - np.asarray(yhat, float))))


# 中文说明：仅对真实出现的类别算召回率，再求均值；单类时就是该类召回率。
def balanced_accuracy(y, yhat):
    """Mean recall over the classes present in y (if only one class is present,
    this is the recall of that class)."""
    y, yhat = np.asarray(y, int), np.asarray(yhat, int)
    recalls = [np.mean(yhat[y == c] == c) for c in (0, 1) if np.any(y == c)]
    return float(np.mean(recalls) * 100)


# 中文说明：分类正确的样本比例，转换为百分数。
def accuracy(y, yhat):
    return float(np.mean(np.asarray(y, int) == np.asarray(yhat, int)) * 100)


# 中文说明：按两列输出分别计算题目要求的四项指标。
def score(truth, pred):
    return {"MAPE": mape(truth["nsw_demand_mw"], pred["nsw_demand_mw"]),
            "MAE": mae(truth["nsw_demand_mw"], pred["nsw_demand_mw"]),
            "BalAcc": balanced_accuracy(truth["nsw_price_up"], pred["nsw_price_up"]),
            "Acc": accuracy(truth["nsw_price_up"], pred["nsw_price_up"])}
