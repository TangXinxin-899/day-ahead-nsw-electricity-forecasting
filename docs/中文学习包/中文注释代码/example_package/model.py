# 中文学习注释版：官方示例：过去七天同槽均值。没有学习参数，只展示接口与配置加载。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""Example model package: a 7-day moving average, for both tasks.

It is deliberately simple and learns nothing from data: it only shows the required
interface, how train.py writes artifacts/ and how __init__ reads them back. A real
package saves fitted models in artifacts/ (for example with joblib.dump or torch.save).

  demand:          average NSW demand at the same half-hour over the last 7 days
  price direction: 1 if the average NSW price at the same half-hour over the last
                   7 days is above the mean NSW price of day D, otherwise 0
"""
import json
import os

import pandas as pd

N_PERIODS = 48


# 中文说明：Forecaster 为评分系统固定类名，不能翻译或随意更改。
class Forecaster:
    # 中文说明：初始化只从 artifact_dir 加载已保存产物；评分限时 60 秒，不能在此训练。
    def __init__(self, artifact_dir: str):
        with open(os.path.join(artifact_dir, "config.json")) as fh:
            self.window_days = int(json.load(fh)["window_days"])

    # 中文说明：预测次日全部 48 个时段，输出索引必须与 weather_next 完全相同；评分限时 20 秒。
    def predict(self, history: pd.DataFrame, weather_next: pd.DataFrame) -> pd.DataFrame:
        k = self.window_days
        # 取 k 个完整日，reshape(k,48) 后沿日维平均，得到每个时槽均值。
        recent = history.iloc[-N_PERIODS * k:]                    # the last k whole days
        demand = recent["nsw_demand"].to_numpy().reshape(k, N_PERIODS).mean(axis=0)
        price = recent["nsw_price"].to_numpy().reshape(k, N_PERIODS).mean(axis=0)
        # 价格分类阈值来自最后一个完整市场日，和七日价格均值分别计算。
        mean_price_day_d = history["nsw_price"].iloc[-N_PERIODS:].mean()
        return pd.DataFrame({
            "nsw_demand_mw": demand,
            "nsw_price_up": (price > mean_price_day_d).astype(int),
        }, index=weather_next.index)
