# 中文学习注释版：官方空白模板，必须实现接口；NotImplementedError 表示此模板本身不能预测。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""Template for your model package. Copy this folder, fill in Forecaster, and add
train.py and artifacts/ next to this file. See example_package/ for a working version.
"""
import pandas as pd


# 中文说明：Forecaster 为评分系统固定类名，不能翻译或随意更改。
class Forecaster:
    # 中文说明：初始化只从 artifact_dir 加载已保存产物；评分限时 60 秒，不能在此训练。
    def __init__(self, artifact_dir: str):
        """Load your fitted models from artifact_dir (e.g. with joblib.load or torch.load).

        Do not train here. Time limit: 60 seconds.
        """
        raise NotImplementedError

    # 中文说明：预测次日全部 48 个时段，输出索引必须与 weather_next 完全相同；评分限时 20 秒。
    def predict(self, history: pd.DataFrame, weather_next: pd.DataFrame) -> pd.DataFrame:
        """Forecast the 48 half-hours of day D+1.

        history: every half-hour from 2010-01-01 00:30 to the end of day D
                 (the interval stamped D+1 00:00), with the same columns as the
                 released CSV, indexed by timestamp.
        weather_next: the 12 weather columns for the 48 half-hours of day D+1.

        Return a DataFrame with exactly 48 rows, the same index as weather_next, and columns
          nsw_demand_mw : float, predicted NSW demand in MW
          nsw_price_up  : int, 1 if the NSW price is predicted to be above the mean NSW
                          price of day D, otherwise 0
        Time limit: 20 seconds per call. No network access; write files only under /tmp.
        """
        raise NotImplementedError
