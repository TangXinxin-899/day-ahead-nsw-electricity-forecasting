# 中文学习注释版：最终训练脚本。根据固定配置拟合两任务，保存模型和来源清单；不重新搜索超参数。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""Reproduce final artifacts from the released CSV; fixed configuration and seed.

Run with Python 3.11 and the course-pinned dependencies:
    python my_package/train.py data/nem_weather_halfhourly_2010_2026.csv
"""
import os
# 在导入数值库前设置默认线程上限；已有环境变量优先。
os.environ.setdefault('OMP_NUM_THREADS','2')
# 在导入数值库前设置默认线程上限；已有环境变量优先。
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
from pathlib import Path
import argparse,json,pickle,hashlib,platform
import numpy as np
import pandas as pd
import sklearn
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.ensemble import HistGradientBoostingRegressor,HistGradientBoostingClassifier
from model import features,demand_anchor


# 中文说明：最终训练脚本。根据固定配置拟合两任务，保存模型和来源清单；不重新搜索超参数。
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('csv'); args=ap.parse_args()
    here=Path(__file__).resolve().parent
    # 读取冻结配置；这里不使用实时周或未来数据调参。
    config=json.loads((here/'training_config.json').read_text())
    # 读取发布 CSV，解析时间戳；训练/分析只用课程数据。
    df=pd.read_csv(args.csv,index_col=0,parse_dates=True).sort_index()
    # 验证无缺失、时间戳唯一且严格每 30 分钟一行。
    if df.isna().any().any() or not df.index.is_unique or not (df.index.to_series().diff().iloc[1:]==pd.Timedelta(minutes=30)).all():
        raise ValueError('Expected complete regular released data')
    x=features(df); day=(df.index-pd.Timedelta(minutes=30)).normalize()
    previous=pd.Series(day-pd.Timedelta(days=1),index=df.index).map(df.nsw_price.groupby(day).mean())
    # 回归标签=真实需求−锚点；分类标签=真实价是否严格大于前日均价。
    targets={'reg':df.nsw_demand.to_numpy()-demand_anchor(x),'clf':(df.nsw_price.to_numpy()>previous.to_numpy()).astype(int)}
    bundle={'threshold':config['threshold']}; masks={}
    # 两个任务分别处理：reg 回归，clf 分类。
    for task in ('reg','clf'):
        # 丢弃因滞后不足产生的非有限特征行。
        mask=np.isfinite(x.to_numpy()).all(axis=1)
        # 仅滑动策略限制到最近三年；扩展策略保留全部有效过去行。
        if 'sliding' in config['final_strategy'][task]:
            mask &= day >= day.max()+pd.Timedelta(days=1)-pd.DateOffset(years=3)
        # 读取已选模型家族及第一阶段选定超参数。
        family=config['selected'][task]; param=config['best'][task+'_'+family]['param']
        # 线性模型要同时拟合标准化器；树模型不需要同样的缩放。
        if family=='linear':
            m=make_pipeline(StandardScaler(),Ridge(alpha=param)) if task=='reg' else make_pipeline(StandardScaler(),LogisticRegression(C=param,max_iter=400,random_state=config['seed']))
        else:
            # 树固定 120 轮、学习率 0.08、L2=10，叶节点上限来自验证选择，关闭内部随机早停。
            kw=dict(max_iter=120,max_leaf_nodes=int(param),learning_rate=.08,l2_regularization=10,early_stopping=False,random_state=config['seed'])
            m=HistGradientBoostingRegressor(**kw) if task=='reg' else HistGradientBoostingClassifier(**kw)
        # 仅在时间掩码允许的行训练；将拟合模型写入对应任务槽。
        m.fit(x.loc[mask],targets[task][mask]); bundle[task]=m
        # 记录最终实际训练首日、末日和样本数以支持复现核查。
        masks[task]={'first_day':str(day[mask].min().date()),'last_day':str(day[mask].max().date()),'rows':int(mask.sum())}
    # 创建最终产物目录，以下写文件仅发生在离线训练。
    out=here/'artifacts'; out.mkdir(exist_ok=True)
    # 保存两个任务模型及概率阈值，推理只加载此包。
    with open(out/'models.pkl','wb') as f: pickle.dump(bundle,f,protocol=4)
    # 记录 CSV SHA256、Python/库版本、实际训练范围及完整配置。
    manifest={'data_sha256':hashlib.sha256(Path(args.csv).read_bytes()).hexdigest(),'python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'sklearn':sklearn.__version__,'training':masks,'config':config}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2))
    print(json.dumps(manifest,indent=2))

# 仅作为主程序执行时运行入口；import 不会调用该入口。
if __name__=='__main__': main()
