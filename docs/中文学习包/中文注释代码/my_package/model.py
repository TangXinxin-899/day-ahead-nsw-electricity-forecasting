# 中文学习注释版：最终推理入口与共享特征函数。训练、离线模拟、评分推理使用同一套特征逻辑；只读产物，无跨日状态。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""Leakage-safe shared day-ahead feature builder and stateless marking interface."""
from pathlib import Path
import pickle
import numpy as np
import pandas as pd

# 六列市场变量：三州需求与价格；只允许历史值作为输入。
MARKET = ['nsw_demand','nsw_price','qld_demand','qld_price','vic_demand','vic_price']
# 三座城市×四类天气，共 12 列，目标日可按规则直接使用。
WEATHER = [f'{c}_{v}' for c in ('syd','mel','bne') for v in ('temp','rh','cloud','solar')]

# 中文说明：构造每个目标时段的特征。市场数据至少滞后一整日；目标日天气可用。不在这里拟合统计预处理。
def features(df):
    """All market features are shifted by >=48 intervals; weather is known by rule.

    Complete, regular half-hour rows are required. No fitted preprocessing here.
    28 days of history suffice, both in offline training and online inference.
    """
    # 按区间开始时刻计算时槽、星期和年内位置，解决午夜跨日归属。
    start = df.index - pd.Timedelta(minutes=30)
    # 把半小时位置编码为 0…47。
    slot = start.hour * 2 + start.minute // 30
    x = pd.DataFrame(index=df.index)
    # 三个日周期谐波，共六列，表达一天中的平滑周期。
    for k in (1,2,3):
        x[f'slot_sin{k}'] = np.sin(2*np.pi*k*slot/48)
        x[f'slot_cos{k}'] = np.cos(2*np.pi*k*slot/48)
    # 两个年周期谐波，共四列，表达季节变化。
    for k in (1,2):
        x[f'year_sin{k}'] = np.sin(2*np.pi*k*start.dayofyear/365.25)
        x[f'year_cos{k}'] = np.cos(2*np.pi*k*start.dayofyear/365.25)
    # 星期独热编码七列，不把周日与周一当线性距离。
    for d in range(7):
        x[f'weekday_{d}'] = (start.dayofweek == d).astype(float)
    # 保留全部 12 列目标时段天气。
    for c in WEATHER:
        x[c] = df[c].to_numpy()
    # 对各州需求、电价构造滞后与汇总特征。
    for c in MARKET:
        v = df[c]
        # 向前移 48×天数行，取相同半小时时槽，不读取目标日真实市场值。
        for lag in (1,2,7,14):
            # 价格用反双曲正弦压缩极端尺度，仍保留负号；需求不做该变换。
            z = v.shift(48*lag)
            x[f'{c}_lag{lag}'] = np.arcsinh(z/100) if 'price' in c else z
        # Mean over past seven *same slots*, never a future slot of target day.
        # 先取前七天的同一时槽再平均，不是目标日内的滚动均值。
        a = pd.concat([v.shift(48*j) for j in range(1,8)],axis=1).mean(axis=1)
        x[f'{c}_slotmean7'] = np.arcsinh(a/100) if 'price' in c else a
    # 市场日归属来自区间开始日期。
    day = start.normalize()
    # 先按市场日求日均，下面映射前一天而非当天的均值。
    daily = df[MARKET].groupby(day).mean()
    # 对各州需求、电价构造滞后与汇总特征。
    for c in MARKET:
        # 把每行目标日映射到已结束的前一日均值，价格仍作 arcsinh。
        z = pd.Series(day-pd.Timedelta(days=1),index=df.index).map(daily[c])
        x[f'{c}_prevdaymean'] = np.arcsinh(z/100) if 'price' in c else z
    # 统一分类阈值为目标日前一天 NSW 均价，不能用目标日均价。
    threshold = pd.Series(day-pd.Timedelta(days=1),index=df.index).map(daily.nsw_price)
    # 三列价格边际：历史同槽价格相对当前分类阈值的差，再作 arcsinh。
    for lag in (1,2,7):
        x[f'price_margin{lag}'] = np.arcsinh((df.nsw_price.shift(48*lag)-threshold)/100)
    # 加入热/冷非线性负荷与相对昨日同槽温差，三城共九列。
    for c in ('syd','mel','bne'):
        x[f'{c}_heat'] = np.maximum(df[f'{c}_temp']-22,0)**2
        x[f'{c}_cold'] = np.maximum(16-df[f'{c}_temp'],0)**2
        x[f'{c}_temp_change'] = df[f'{c}_temp']-df[f'{c}_temp'].shift(48)
    # 周末标志与第一日谐波交互，共两列，让周末日内曲线不同。
    x['weekend_sin'] = (start.dayofweek>=5)*x.slot_sin1
    x['weekend_cos'] = (start.dayofweek>=5)*x.slot_cos1
    # 统一为 float32；前 14 天因最长滞后有非有限值，训练时剔除。
    return x.astype('float32')

# 中文说明：需求锚点：昨天同槽与上周同槽的等权均值，回归只学习相对此锚点的偏差。
def demand_anchor(x):
    return .5*(x.nsw_demand_lag1.to_numpy()+x.nsw_demand_lag7.to_numpy())

# 中文说明：Forecaster 为评分系统固定类名，不能翻译或随意更改。
class Forecaster:
    # 中文说明：初始化只从 artifact_dir 加载已保存产物；评分限时 60 秒，不能在此训练。
    def __init__(self, artifact_dir: str):
        # 加载已经拟合的回归器、分类器及概率阈值，不重新拟合。
        with open(Path(artifact_dir)/'models.pkl','rb') as f:
            self.bundle = pickle.load(f)

    # 中文说明：预测次日全部 48 个时段，输出索引必须与 weather_next 完全相同；评分限时 20 秒。
    def predict(self, history: pd.DataFrame, weather_next: pd.DataFrame) -> pd.DataFrame:
        # 先检查是否恰好提供次日 48 个时段。
        if len(weather_next)!=48:
            raise ValueError('Expected exactly 48 forecast intervals')
        # Input history is immutable. Only weather is added for tomorrow.
        # 只拷贝最后 28 天以控制开销，也避免修改调用方的 history。
        tail = history.iloc[-28*48:].copy()
        # 对齐到历史列，次日市场列留为 NaN；因此不能偷偷拿到次日市场真值。
        future = weather_next.reindex(columns=tail.columns)
        # 拼接历史与只有天气的未来块，使用和训练完全相同的特征计算。
        combined = pd.concat([tail,future])
        # 只取末尾目标日 48 行作为模型输入。
        x = features(combined).iloc[-48:]
        # 出现 NaN/无穷说明历史不足或输入不合规，主动报错。
        if not np.isfinite(x.to_numpy()).all():
            raise ValueError('Non-finite features or insufficient regular history')
        # 回归器预测的是残差，加回锚点才得到最终 MW。
        demand = self.bundle['reg'].predict(x)+demand_anchor(x)
        # 取类别 1 的概率，与保存的 0.5 概率阈值比较；这不是昨日价格均值阈值。
        price = self.bundle['clf'].predict_proba(x)[:,1] >= self.bundle['threshold']
        # 需求裁剪到评分允许的 0—20000 MW；类别转整数，输出索引保持不变。
        return pd.DataFrame({'nsw_demand_mw':np.clip(demand,0,20000).astype(float),
                             'nsw_price_up':price.astype(int)},index=weather_next.index)
