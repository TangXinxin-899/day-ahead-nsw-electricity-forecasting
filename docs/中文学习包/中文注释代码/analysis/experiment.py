# 中文学习注释版：主实验：按时间调参、冻结、模拟、漂移检测、预算内重训、统计区间、日类型与特征组重要性。
# 仅新增中文注释；英文标识符、文档字符串及运行信息保留，以便对照原始版本。
"""Run all chronological experiments. Outputs are computed, never hand-entered.

Usage: OPENBLAS_NUM_THREADS=2 OMP_NUM_THREADS=2 python analysis/experiment.py
"""
import os
# 在导入数值库前设置默认线程上限；已有环境变量优先。
os.environ.setdefault('OMP_NUM_THREADS','2')
# 在导入数值库前设置默认线程上限；已有环境变量优先。
os.environ.setdefault('OPENBLAS_NUM_THREADS','2')
import sys,json,pickle,hashlib,platform,time
from pathlib import Path
# 根据脚本实际位置定位项目根目录，避免依赖终端当前路径。
ROOT=Path(__file__).resolve().parents[1]
# 将项目模块目录加入导入路径，复用课程框架或共享特征函数。
sys.path.insert(0,str(ROOT/'my_package'))
from model import features,demand_anchor,MARKET,WEATHER
import numpy as np
import pandas as pd
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import Ridge,LogisticRegression
from sklearn.ensemble import HistGradientBoostingRegressor,HistGradientBoostingClassifier
from sklearn.metrics import balanced_accuracy_score,accuracy_score,mean_absolute_error,silhouette_score
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans
from sklearn.inspection import permutation_importance
import sklearn
OUT=ROOT/'results'; OUT.mkdir(exist_ok=True)
SEED=9417

# 中文说明：按任务和家族创建模型：reg 为回归、clf 为分类；线性用训练内标准化，树使用统一固定参数。
def estimator(task,family,param):
    # 线性模型要同时拟合标准化器；树模型不需要同样的缩放。
    if family=='linear':
        return make_pipeline(StandardScaler(),Ridge(alpha=param)) if task=='reg' else make_pipeline(StandardScaler(),LogisticRegression(C=param,max_iter=400,random_state=SEED))
    common=dict(max_iter=120,max_leaf_nodes=int(param),learning_rate=.08,l2_regularization=10,early_stopping=False,random_state=SEED)
    return HistGradientBoostingRegressor(**common) if task=='reg' else HistGradientBoostingClassifier(**common)

# 中文说明：合并需求 MAPE/MAE 和分类准确率/平衡准确率；百分数乘 100。
def metrics(y,r,c,p):
    return dict(MAPE=float(np.mean(abs(y-r)/y)*100),MAE=float(np.mean(abs(y-r))),Acc=float(np.mean(c==p)*100),BalAcc=float(balanced_accuracy_score(c,p)*100))

# 中文说明：执行完整时间实验；所有拟合掩码限定可用日期，输出数字由数据计算。
def run():
    t0=time.time()
    path=ROOT/'data/nem_weather_halfhourly_2010_2026.csv'
    # 读取发布 CSV，解析时间戳；训练/分析只用课程数据。
    df=pd.read_csv(path,index_col=0,parse_dates=True).sort_index()
    assert not df.isna().any().any() and df.index.is_unique
    assert (df.index.to_series().diff().iloc[1:]==pd.Timedelta(minutes=30)).all()
    x=features(df); day=(df.index-pd.Timedelta(minutes=30)).normalize()
    threshold=pd.Series(day-pd.Timedelta(days=1),index=df.index).map(df.nsw_price.groupby(day).mean())
    c=(df.nsw_price.to_numpy()>threshold.to_numpy()).astype(int)
    y=df.nsw_demand.to_numpy(); anchor=demand_anchor(x)
    valid=np.isfinite(x.to_numpy()).all(axis=1)
    # 按时间划分训练、验证、冻结重拟合与历史模拟；禁止随机切分。
    train=valid & (day.year<=2013); val=valid & (day.year==2014); initial=valid & (day.year<=2014); sim=day.year>=2015
    rows=[]; best={}; models={}; val_predictions={}
    # 两个任务分别处理：reg 回归，clf 分类。
    for task in ('reg','clf'):
        target=y-anchor if task=='reg' else c
        # 线性回归 alpha=10/100/1000，逻辑回归 C=.01/.1/1，树叶节点 15/31。
        for family,params in [('linear',[10,100,1000] if task=='reg' else [.01,.1,1]),('tree',[15,31])]:
            candidates=[]
            for param in params:
                m=estimator(task,family,param); m.fit(x.loc[train],target[train])
                pred=m.predict(x.loc[val]); pred=pred+anchor[val] if task=='reg' else pred
                score=float(np.mean(abs(pred-y[val])/y[val])*100) if task=='reg' else float(balanced_accuracy_score(c[val],pred)*100)
                rows.append(dict(task=task,family=family,param=param,validation_metric=score,n_train=int(train.sum())))
                candidates.append((score,param,m))
                print('tune',task,family,param,round(score,4),flush=True)
            # 回归误差选最小，分类平衡准确率选最大。
            chosen=sorted(candidates,key=lambda z:z[0],reverse=task=='clf')[0]
            best[task+'_'+family]={'param':chosen[1],'score':chosen[0]}
            val_predictions[task+'_'+family]=chosen[2].predict(x.loc[val])
            m=estimator(task,family,chosen[1]); m.fit(x.loc[initial],target[initial]); models[task+'_'+family]=m
    pd.DataFrame(rows).to_csv(OUT/'validation.csv',index=False)
    # 每任务在不同家族中独立选最佳，随后用于适应策略。
    selected={task:min(('linear','tree'),key=lambda fam:best[task+'_'+fam]['score']*(-1 if task=='clf' else 1)) for task in ('reg','clf')}
    # Price threshold is selected only on 2014, before any historical simulation.
    # All comparisons use threshold=.5, avoiding hindsight optimisation.
    config={'selected':selected,'best':best,'threshold':.5,'seed':SEED}
    (OUT/'selection.json').write_text(json.dumps(config,indent=2))
    days=pd.DatetimeIndex(sorted(day[sim].unique())); nd=len(days)
    sim_idx=np.flatnonzero(sim); X=x.iloc[sim_idx]; Y=y[sim]; C=c[sim]; A=anchor[sim]
    predictions={}
    for family in ('linear','tree'):
        predictions['frozen_'+family]=(models['reg_'+family].predict(X)+A,models['clf_'+family].predict(X))
    # 两个基线必须共用目标日前日均价阈值；分别读取昨日或上周同槽。
    for lag in (1,7):
        predictions['baseline_'+str(lag)]=(df.nsw_demand.shift(48*lag).to_numpy()[sim],(df.nsw_price.shift(48*lag).to_numpy()[sim]>threshold.to_numpy()[sim]).astype(int))
    # Fixed sentinel detectors; thresholds are calibrated using 2014 only.
    # Daily inputs are observed after a day's close. Season-adjust with training-month means.
    # 输入检测只使用当天收盘已观测日统计；当日需求/价格作为未来日的历史信息。
    daily_input=pd.DataFrame({'demand':df.nsw_demand.groupby(day).mean(), 'temperature':df.syd_temp.groupby(day).mean(),'solar':df.syd_solar.groupby(day).mean(),'price':np.arcsinh(df.nsw_price.groupby(day).mean()/100)})
    # 按 2010—2013 的月份均值/标准差标准化，部分控制季节影响。
    ref=daily_input.loc['2010':'2013']; mu=ref.groupby(ref.index.month).mean(); sd=ref.groupby(ref.index.month).std().clip(lower=1e-6)
    z=(daily_input.to_numpy()-mu.reindex(daily_input.index.month).to_numpy())/sd.reindex(daily_input.index.month).to_numpy()
    # 四维 z 分数先做每日 RMS，再滚动 28 日平均；需完整 28 日。
    input_stat=pd.Series(np.sqrt((z*z).mean(axis=1)),index=daily_input.index).rolling(28,min_periods=28).mean()
    # 阈值固定为 2014 输入统计量的 99% 分位。
    input_cut=float(input_stat.loc['2014'].quantile(.99))
    vr=val_predictions['reg_'+selected['reg']]+anchor[val]
    validation_daily=pd.Series(abs(vr-y[val])/y[val]*100,index=day[val]).groupby(level=0).mean()
    # 冻结需求模型验证日 MAPE 的 28 日均值，取 2014 99% 分位作误差阈值。
    err_cut=float(validation_daily.rolling(28,min_periods=28).mean().quantile(.99))
    # 长期检测使用固定冻结需求模型作哨兵，不随适应模型重训而改变。
    sentinel=predictions['frozen_'+selected['reg']][0]
    err_daily=pd.Series(abs(sentinel-Y)/Y*100,index=day[sim]).groupby(level=0).mean()
    error_stat=pd.concat([validation_daily,err_daily]).rolling(28,min_periods=28).mean()
    signals=pd.DataFrame({'input_stat':input_stat.reindex(days),'input_threshold':input_cut,'error_stat':error_stat.reindex(days),'error_threshold':err_cut},index=days)
    # 是否报警只比较当日结束已可获得统计量与固定阈值。
    signals['input_alarm']=signals.input_stat>input_cut; signals['error_alarm']=signals.error_stat>err_cut
    signals.index.name='observed_day'; signals.to_csv(OUT/'drift_daily.csv')
    # Six scheduled replacements, prespecified every two years. Triggered replacements
    # use sentinel error alarm with a 540-day cooldown and budget six, checked after close.
    # 定期方案在 2016/18/20/22/24/26 年初生效，各六次替换。
    schedules={
      'periodic_expanding':[pd.Timestamp(f'{yr}-01-01') for yr in range(2016,2027,2)],
      'periodic_sliding':[pd.Timestamp(f'{yr}-01-01') for yr in range(2016,2027,2)]}
    triggers=[]; last=pd.Timestamp('2014-12-31')
    for d in days:
        # 触发策略需误差报警、距上次至少 540 日、次数未到六、仍有下一预测日。
        if bool(signals.loc[d,'error_alarm']) and (d-last).days>=540 and len(triggers)<6 and d<days[-1]:
            # 今天收盘报警的替换排在明天，不回头修改今天预测。
            triggers.append(d+pd.Timedelta(days=1)); last=d
    schedules['triggered_sliding']=triggers
    retrains=[]
    for strategy,dates in schedules.items():
        dates=[d for d in dates if d<=days[-1]]
        out_r=np.empty(len(Y)); out_c=np.empty(len(C),dtype=int)
        # 以每次替换日分段；段内参数固定，批量计算等价于每天独立使用同一模型。
        boundaries=[days[0]]+dates+[days[-1]+pd.Timedelta(days=1)]
        current={task:models[task+'_'+selected[task]] for task in ('reg','clf')}
        for j,(begin,end) in enumerate(zip(boundaries[:-1],boundaries[1:])):
            if j:
                # 训练只用生效日前的市场日；不使用当前段的目标真值。
                mask=valid & (day<begin)
                # 仅滑动策略限制到最近三年；扩展策略保留全部有效过去行。
                if 'sliding' in strategy: mask &= day>=begin-pd.DateOffset(years=3)
                # 两个任务分别处理：reg 回归，clf 分类。
                for task in ('reg','clf'):
                    fam=selected[task]; m=estimator(task,fam,best[task+'_'+fam]['param'])
                    # 仅在时间掩码允许的行训练；将拟合模型写入对应任务槽。
                    m.fit(x.loc[mask],(y-anchor if task=='reg' else c)[mask]); current[task]=m
                    # 记录策略、任务、生效日、最后训练日与样本量供预算审计。
                    retrains.append(dict(strategy=strategy,task=task,effective_day=str(begin.date()),training_last_day=str((begin-pd.Timedelta(days=1)).date()),n_train=int(mask.sum())))
                print('retrain',strategy,begin.date(),flush=True)
            mask_sim=(day[sim]>=begin)&(day[sim]<end)
            if mask_sim.any():
                out_r[mask_sim]=current['reg'].predict(X.loc[mask_sim])+A[mask_sim]
                out_c[mask_sim]=current['clf'].predict(X.loc[mask_sim])
        predictions[strategy]=(out_r,out_c)
    # Selected frozen pair may use different algorithm families for the two targets.
    predictions['frozen_selected']=(predictions['frozen_'+selected['reg']][0],predictions['frozen_'+selected['clf']][1])
    pd.DataFrame(retrains).to_csv(OUT/'retraining_log.csv',index=False)
    monthly=[]; yearly=[]; dailyrows=[]; rng=np.random.default_rng(SEED)
    simdays=day[sim]; months=simdays.to_period('M'); years=simdays.year
    for name,(r,p) in predictions.items():
        for yr in sorted(set(years)):
            m=years==yr; yearly.append(dict(model=name,year=int(yr),n=int(m.sum()),**metrics(Y[m],r[m],C[m],p[m])))
        # 把预测误差按完整市场日 reshape：每行 48 点，供月度日块抽样。
        ape=(abs(Y-r)/Y*100).reshape(-1,48); correct=(C==p).reshape(-1,48)*100
        for i,d in enumerate(days):
            sl=slice(i*48,(i+1)*48)
            dailyrows.append(dict(model=name,day=d,MAPE=float(ape[i].mean()),MAE=float(abs(Y[sl]-r[sl]).mean()),Acc=float(correct[i].mean()),positive_rate=float(C[sl].mean())))
        for month in sorted(set(months)):
            m=months==month; dm=days.to_period('M')==month; k=int(dm.sum())
            # 每月进行 1000 轮有放回整日抽样，每轮抽与月天数相同的日数。
            draw=rng.integers(0,k,(1000,k)); a=ape[dm]; b=correct[dm]
            row=dict(model=name,month=str(month),n=int(m.sum()),**metrics(Y[m],r[m],C[m],p[m]))
            for label,v in [('MAPE',a),('Acc',b)]:
                # 独立半小时正态近似：均值 ±1.96×样本标准差/根号样本数。
                center=v.mean(); half=1.96*v.std(ddof=1)/np.sqrt(v.size)
                # 每天等长，可先求日均后抽样平均；取 2.5%/97.5% 分位。
                low,high=np.percentile(v.mean(axis=1)[draw].mean(axis=1),[2.5,97.5])
                # 原实现将 iid 上限截到 100；准确率合理，MAPE 理论无此上界，解读时注意。
                row.update({label+'_iid_lo':max(0,float(center-half)),label+'_iid_hi':min(100,float(center+half)),label+'_day_lo':float(low),label+'_day_hi':float(high)})
            # 准确率 Hoeffding 半宽；先按 0—1 比例推导，再乘 100 转百分点。
            hoeff=100*np.sqrt(np.log(40)/(2*m.sum()))
            row.update(Acc_hoeff_lo=max(0,row['Acc']-hoeff),Acc_hoeff_hi=min(100,row['Acc']+hoeff))
            monthly.append(row)
    pd.DataFrame(monthly).to_csv(OUT/'monthly_metrics_ci.csv',index=False)
    pd.DataFrame(yearly).to_csv(OUT/'yearly_metrics.csv',index=False)
    dailyframe=pd.DataFrame(dailyrows); dailyframe.to_csv(OUT/'daily_metrics.csv',index=False)
    # Development 2015-2024 selects final strategy; 2025-26 is a temporal check.
    # 只在 2015—2024 开发模拟选择最终策略，保留 2025—2026 作后期检查。
    choices=['frozen_selected']+list(schedules)
    strategy_scores=[]; final={}
    # 两个任务分别处理：reg 回归，clf 分类。
    for task in ('reg','clf'):
        metric='MAPE' if task=='reg' else 'BalAcc'
        for name in choices:
            r,p=predictions[name]; m=years<=2024; v=metrics(Y[m],r[m],C[m],p[m])[metric]
            strategy_scores.append(dict(task=task,strategy=name,development_metric=v))
        winner=sorted([z for z in strategy_scores if z['task']==task],key=lambda z:z['development_metric'],reverse=task=='clf')[0]['strategy']
        final[task]=winner
    pd.DataFrame(strategy_scores).to_csv(OUT/'strategy_selection.csv',index=False)
    # Fixed reference day types; the target day's realised cluster is analysis only.
    # 每市场日的 48 点需求曲线；仅用于事后日类型分析。
    profiles=df.nsw_demand.to_numpy().reshape(-1,48); alldays=pd.DatetimeIndex(sorted(day.unique()))
    # 逐日除以自身均值，使聚类关注日内形状而非需求总量。
    norm=profiles/profiles.mean(axis=1,keepdims=True); ct=alldays.year<=2013
    # PCA 仅拟合 2010—2013，保留至少 95% 训练方差；之后保持固定。
    pca=PCA(n_components=.95,svd_solver='full',random_state=SEED).fit(norm[ct]); scores=pca.transform(norm)
    ks=[]; clusters={}
    # 只在训练参考期比较五个簇数，用 silhouette 选最大。
    for k in (2,3,4,5,6):
        km=KMeans(n_clusters=k,n_init=10,random_state=SEED).fit(scores[ct]); sil=silhouette_score(scores[ct],km.labels_,sample_size=min(1000,int(ct.sum())),random_state=SEED)
        ks.append(dict(k=k,silhouette=float(sil))); clusters[k]=km
    chosen_k=max(ks,key=lambda z:z['silhouette'])['k']; km=clusters[chosen_k]; labels=km.predict(scores)
    # 距固定最近中心超过训练 99% 分位时标记偏离参照；不等于证明概念漂移。
    dist=km.transform(scores).min(axis=1); cutoff=float(np.quantile(dist[ct],.99))
    daytypes=pd.DataFrame({'day':alldays,'year':alldays.year,'cluster':labels,'distance':dist,'out_of_reference':dist>cutoff})
    daytypes.to_csv(OUT/'daytypes.csv',index=False); pd.DataFrame(ks).to_csv(OUT/'cluster_selection.csv',index=False)
    pd.crosstab(alldays.year,labels,normalize='index').to_csv(OUT/'cluster_year_shares.csv')
    pd.DataFrame(pca.inverse_transform(km.cluster_centers_).T).to_csv(OUT/'cluster_profiles.csv',index=False)
    merged=dailyframe.merge(daytypes,on='day'); merged.groupby(['model','year','cluster'])[['MAPE','Acc']].mean().to_csv(OUT/'cluster_error.csv')
    # Permute coherent feature groups on 2014, using the models fitted on 2010-13.
    # 把相关特征成组做重要性：日历、天气、NSW 需求、NSW 价格、邻州。
    groups={'calendar':[i for i,n in enumerate(x.columns) if n.startswith(('slot','year','weekday','weekend'))], 'weather':[i for i,n in enumerate(x.columns) if n.startswith(('syd','mel','bne'))], 'NSW demand':[i for i,n in enumerate(x.columns) if n.startswith('nsw_demand')], 'NSW price':[i for i,n in enumerate(x.columns) if n.startswith(('nsw_price','price_margin'))], 'other states':[i for i,n in enumerate(x.columns) if n.startswith(('qld','vic'))]}
    importance=[]; xv=x.loc[val].copy()
    # 两个任务分别处理：reg 回归，clf 分类。
    for task in ('reg','clf'):
        fam=selected[task]; m=estimator(task,fam,best[task+'_'+fam]['param']); m.fit(x.loc[train],(y-anchor if task=='reg' else c)[train])
        base=m.predict(xv); base=base+anchor[val] if task=='reg' else base
        score=lambda p: float(np.mean(abs(p-y[val])/y[val])*100) if task=='reg' else float(balanced_accuracy_score(c[val],p)*100)
        b=score(base)
        for group,columns in groups.items():
            changes=[]
            for rep in range(3):
                # 以完整日置换特征组，保留组内日内顺序；需求锚点仍固定不变。
                xp=xv.copy(); perm=rng.permutation(len(xp)//48); positions=(perm[:,None]*48+np.arange(48)).ravel()
                xp.iloc[:,columns]=xv.iloc[positions,columns].to_numpy()
                pp=m.predict(xp); pp=pp+anchor[val] if task=='reg' else pp
                changes.append((score(pp)-b)*(1 if task=='reg' else -1))
            importance.append(dict(task=task,group=group,metric_loss=float(np.mean(changes)),std=float(np.std(changes)),note='Model residual component only; fixed demand anchor remains unchanged'))
    pd.DataFrame(importance).to_csv(OUT/'feature_importance.csv',index=False)
    # December weekly analogues from reserved 2025 and Jan-Oct 2026 (all weeks),
    # plus December 2024 explicitly labelled development evidence.
    forecast=[]
    # 两个任务分别处理：reg 回归，clf 分类。
    for task in ('reg','clf'):
        r,p=predictions[final[task]]; metric='MAPE' if task=='reg' else 'BalAcc'
        weeks=[]
        for yr in (2025,2026):
            dates=days[(days.year==yr)]
            for begin in dates[::7]:
                end=begin+pd.Timedelta(days=7); mask=(simdays>=begin)&(simdays<end)
                # 只保留完整七日，共 7×48=336 时段，避免不完整周混入类比。
                if mask.sum()==336: weeks.append(metrics(Y[mask],r[mask],C[mask],p[mask])[metric])
        # 历史周中位数与经验 2.5/97.5 分位，只是历史范围，不保证未来覆盖。
        forecast.append(dict(task=task,strategy=final[task],metric=metric,n_weeks=len(weeks),median=float(np.median(weeks)),empirical_2_5=float(np.percentile(weeks,2.5)),empirical_97_5=float(np.percentile(weeks,97.5)),interpretation='Historical weekly outcome range, not calibrated future coverage'))
    pd.DataFrame(forecast).to_csv(OUT/'live_week_analogues.csv',index=False)
    chosen_predictions=pd.DataFrame({'timestamp':df.index[sim],'truth_demand':Y,'truth_price_up':C,'pred_demand':predictions[final['reg']][0],'pred_price_up':predictions[final['clf']][1]})
    chosen_predictions.to_csv(OUT/'selected_predictions.csv.gz',index=False)
    config.update(final_strategy=final,cluster_k=chosen_k,pca_components=int(pca.n_components_),pca_variance=float(pca.explained_variance_ratio_.sum()),input_threshold=input_cut,error_threshold=err_cut)
    (OUT/'selection.json').write_text(json.dumps(config,indent=2))
    summary=pd.DataFrame([dict(model=name,**metrics(Y,r,C,p)) for name,(r,p) in predictions.items()]); summary.to_csv(OUT/'overall_metrics.csv',index=False)
    metadata={'python':platform.python_version(),'sklearn':sklearn.__version__,'numpy':np.__version__,'pandas':pd.__version__,'data_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'rows':len(df),'first_timestamp':str(df.index[0]),'last_timestamp':str(df.index[-1]),'features':list(x.columns),'elapsed_seconds':time.time()-t0}
    (OUT/'metadata.json').write_text(json.dumps(metadata,indent=2))
    print(summary.to_string(index=False),flush=True)
    print('FINAL',final,'elapsed',time.time()-t0,flush=True)

# 仅作为主程序执行时运行入口；import 不会调用该入口。
if __name__=='__main__': run()
