# 中文学习注释版：补齐各家族验证四指标；从既有模拟预测提取十二月完整七日类比。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""All four validation metrics for each algorithm family and seasonal analogues."""
from pathlib import Path
import json,sys
# 根据脚本实际位置定位项目根目录，避免依赖终端当前路径。
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'analysis'),str(ROOT/'my_package')]
from experiment import estimator,metrics
from model import features,demand_anchor
import numpy as np
import pandas as pd
R=ROOT/'results'; cfg=json.loads((R/'selection.json').read_text())
# 读取发布 CSV，解析时间戳；训练/分析只用课程数据。
df=pd.read_csv(ROOT/'data/nem_weather_halfhourly_2010_2026.csv',index_col=0,parse_dates=True);x=features(df);day=(df.index-pd.Timedelta(minutes=30)).normalize();a=demand_anchor(x);y=df.nsw_demand.to_numpy()
th=pd.Series(day-pd.Timedelta(days=1),index=df.index).map(df.nsw_price.groupby(day).mean());c=(df.nsw_price.to_numpy()>th.to_numpy()).astype(int);tr=np.isfinite(x.to_numpy()).all(axis=1)&(day.year<=2013);va=day.year==2014;rows=[]
for family in ('linear','tree'):
    pred={}
    # 两个任务分别处理：reg 回归，clf 分类。
    for task in ('reg','clf'):
        m=estimator(task,family,cfg['best'][task+'_'+family]['param']);m.fit(x.loc[tr],(y-a if task=='reg' else c)[tr]);pred[task]=m.predict(x.loc[va])
    rows.append(dict(family=family,**metrics(y[va],pred['reg']+a[va],c[va],pred['clf'])))
pd.DataFrame(rows).to_csv(R/'validation_all_metrics.csv',index=False)
p=pd.read_csv(R/'selected_predictions.csv.gz',parse_dates=['timestamp']);day=(p.timestamp-pd.Timedelta(minutes=30)).dt.normalize();rows=[]
for year in range(2020,2026):
    for start in (1,8,15,22):
        begin=pd.Timestamp(year,12,start);mask=(day>=begin)&(day<begin+pd.Timedelta(days=7));t=p.loc[mask]
        if len(t)==336: rows.append(dict(year=year,week_start=str(begin.date()),period='reserved' if year==2025 else 'development',**metrics(t.truth_demand.to_numpy(),t.pred_demand.to_numpy(),t.truth_price_up.to_numpy(),t.pred_price_up.to_numpy())))
pd.DataFrame(rows).to_csv(R/'december_week_analogues.csv',index=False)
print(pd.DataFrame(rows).to_string(index=False))
