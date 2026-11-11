"""Read-only analysis of existing results; outputs only to this local review folder."""
from pathlib import Path
import json,hashlib,sys,platform
import numpy as np
import pandas as pd
ROOT=Path('/Users/tangxinxin/Documents/ChatGPT/02-26t3/comp9417-group-project')
R=ROOT/'results';O=Path(__file__).resolve().parents[1];T=O/'tables';V=O/'verification'
DATA=Path('/Users/tangxinxin/研究生-本地/1-1专业课/26-T3-9417/group project/chatGPT/版本1-comp9417_project_kit/data/nem_weather_halfhourly_2010_2026.csv')
checks={}
def save(df,name):df.to_csv(T/(name+'.csv'),index=False)
def md(df):
 def fmt(v):
  if pd.isna(v):return '—'
  if isinstance(v,(float,np.floating)):return f'{v:.4f}'
  if isinstance(v,pd.Timestamp):return str(v.date())
  return str(v)
 return '\n'.join(['| '+' | '.join(map(str,df.columns))+' |','| '+' | '.join(['---']*len(df.columns))+' |']+['| '+' | '.join(fmt(v) for v in row)+' |' for row in df.itertuples(index=False,name=None)])
def write(name,s):(O/name).write_text(s.strip()+'\n')
d=pd.read_csv(R/'drift_daily.csv',parse_dates=['observed_day']).set_index('observed_day')
logs=pd.read_csv(R/'retraining_log.csv',parse_dates=['effective_day','training_last_day'])
monthly=pd.read_csv(R/'monthly_metrics_ci.csv');daily=pd.read_csv(R/'daily_metrics.csv',parse_dates=['day']);overall=pd.read_csv(R/'overall_metrics.csv')
cfg=json.loads((R/'selection.json').read_text())
checks['4322_complete_simulation_days']=len(d)==4322 and (d.index.to_series().diff().dropna()==pd.Timedelta(days=1)).all()
checks['alarm_definitions_match']=bool(((d.input_stat>d.input_threshold)==d.input_alarm).all() and ((d.error_stat>d.error_threshold)==d.error_alarm).all())
checks['training_strictly_before_effective']=bool((logs.training_last_day<logs.effective_day).all())
checks['training_through_previous_day']=bool(((logs.effective_day-logs.training_last_day).dt.days==1).all())
counts=logs.groupby(['strategy','task']).size().rename('retrain_count').reset_index();save(counts,'retrain_counts');checks['six_per_strategy_task']=bool((counts.retrain_count==6).all())
checks['same_replacement_days_both_tasks']=bool(all(g[g.task=='reg'].effective_day.tolist()==g[g.task=='clf'].effective_day.tolist() for _,g in logs.groupby('strategy')))
# 重放当天可获信号的触发决策，详细区分冷却、预算与实际替换。
last=pd.Timestamp('2014-12-31');used=0;events=[];expected=[]
for day,row in d.iterrows():
 elapsed=(day-last).days;ready=elapsed>=540;before=used
 if not row.error_alarm:reason='no_error_alarm'
 elif used>=6:reason='budget_exhausted'
 elif not ready:reason='cooldown'
 elif day==d.index[-1]:reason='no_next_simulation_day'
 else:
  reason='replace_next_day';used+=1;expected.append(day+pd.Timedelta(days=1));last=day
 events.append({'observed_day':day,'input_alarm':bool(row.input_alarm),'error_alarm':bool(row.error_alarm),'days_since_last_alarm_used':elapsed,'cooldown_ready':ready,'budget_used_before':before,'decision':reason,'effective_day':day+pd.Timedelta(days=1) if reason=='replace_next_day' else pd.NaT})
event=pd.DataFrame(events);save(event,'daily_trigger_decisions')
actual=logs[(logs.strategy=='triggered_sliding')&(logs.task=='reg')].effective_day.tolist();checks['trigger_replay_matches_log']=expected==actual
checks['all_triggers_use_previous_close_alarm']=bool(d.loc[pd.DatetimeIndex(actual)-pd.Timedelta(days=1),'error_alarm'].all())
tr=logs[logs.task=='reg'].copy();tr['trigger_observed_day']=tr.effective_day-pd.Timedelta(days=1);tr['replacement_number']=tr.groupby('strategy').cumcount()+1
tr['training_first_day']=[pd.Timestamp('2010-01-15') if r.strategy=='periodic_expanding' else r.effective_day-pd.DateOffset(years=3) for r in tr.itertuples()]
tr['window_rule']=np.where(tr.strategy.eq('periodic_expanding'),'all_past_valid_rows','previous_three_years')
for prefix in ['input','error']:
 tr[prefix+'_stat_previous_close']=[d.loc[x,prefix+'_stat'] for x in tr.trigger_observed_day]
 tr[prefix+'_alarm_previous_close']=[d.loc[x,prefix+'_alarm'] for x in tr.trigger_observed_day]
tr['days_since_previous_trigger_alarm']=np.nan
mask=tr.strategy=='triggered_sliding';obs=tr.loc[mask,'trigger_observed_day'];tr.loc[mask,'days_since_previous_trigger_alarm']=obs.diff().dt.days.to_numpy();tr.loc[tr[mask].index[0],'days_since_previous_trigger_alarm']=(obs.iloc[0]-pd.Timestamp('2014-12-31')).days
tr['tasks']='reg_and_clf';save(tr,'replacement_timeline')
# 连续报警段，不把持续报警误计为替换次数。
episodes=[];summ=[]
for prefix in ['input','error']:
 alarm=d[prefix+'_alarm'];gid=alarm.ne(alarm.shift()).cumsum();parts=d[alarm].groupby(gid[alarm])
 for _,g in parts:
  begin=g.index.min();end=g.index.max();dates=[x for x in actual if begin<=x-pd.Timedelta(days=1)<=end]
  episodes.append({'detector':prefix,'start':begin,'end':end,'alarm_days':len(g),'peak_stat':g[prefix+'_stat'].max(),'triggered_replacements_within_episode':len(dates) if prefix=='error' else 0,'effective_days':';'.join(str(x.date()) for x in dates) if prefix=='error' else ''})
 rows=[x for x in episodes if x['detector']==prefix];summ.append({'detector':prefix,'threshold':d[prefix+'_threshold'].iloc[0],'first_alarm':d.index[alarm][0],'last_alarm':d.index[alarm][-1],'alarm_days':int(alarm.sum()),'alarm_share_pct':100*alarm.mean(),'episodes':len(rows),'longest_episode_days':max(x['alarm_days'] for x in rows),'triggers_used':6 if prefix=='error' else 0})
ep=pd.DataFrame(episodes);save(ep,'alarm_episodes_verified');summary=pd.DataFrame(summ);save(summary,'detector_summary')
old=pd.read_csv(R/'alarm_episodes.csv');checks['alarm_episodes_match_existing']=len(old)==len(ep) and old[['detector','start','end','alarm_days']].astype(str).equals(ep[['detector','start','end','alarm_days']].assign(start=ep.start.dt.strftime('%Y-%m-%d'),end=ep.end.dt.strftime('%Y-%m-%d')).astype(str))
# 重算输入检测器完整 2010—2026 数据，只读课程 CSV。
df=pd.read_csv(DATA,index_col=0,parse_dates=True).sort_index();day=(df.index-pd.Timedelta(minutes=30)).normalize()
inp=pd.DataFrame({'demand':df.nsw_demand.groupby(day).mean(),'temperature':df.syd_temp.groupby(day).mean(),'solar':df.syd_solar.groupby(day).mean(),'price':np.arcsinh(df.nsw_price.groupby(day).mean()/100)})
ref=inp.loc['2010':'2013'];mu=ref.groupby(ref.index.month).mean();sd=ref.groupby(ref.index.month).std().clip(lower=1e-6)
z=(inp.to_numpy()-mu.reindex(inp.index.month).to_numpy())/sd.reindex(inp.index.month).to_numpy()
s=pd.Series(np.sqrt((z*z).mean(axis=1)),index=inp.index).rolling(28,min_periods=28).mean();cut=float(s.loc['2014'].quantile(.99))
checks['input_threshold_reproduced']=bool(abs(cut-cfg['input_threshold'])<1e-12)
checks['input_statistics_reproduced']=bool(np.max(np.abs(s.reindex(d.index)-d.input_stat))<1e-10)
checks['input_alarms_reproduced']=bool(((s.reindex(d.index)>cut)==d.input_alarm).all())
pd.DataFrame({'month':mu.index,**{f'{c}_mean':mu[c] for c in mu},**{f'{c}_sd':sd[c] for c in sd}}).to_csv(T/'input_reference_monthly_moments.csv',index=False)
# 从月度 Acc/BalAcc 与真实类别计数恢复整数混淆矩阵，避免错误地平均月度 BalAcc。
prev=pd.Series(day-pd.Timedelta(days=1),index=df.index).map(df.nsw_price.groupby(day).mean())
yclass=(df.nsw_price.to_numpy()>prev.to_numpy()).astype(int)
stored=pd.read_csv(R/'selected_predictions.csv.gz',parse_dates=['timestamp'])
stored_day=(stored.timestamp-pd.Timedelta(minutes=30)).dt.normalize()
class_counts=pd.DataFrame({'month':stored_day.dt.to_period('M').astype(str),'c':stored.truth_price_up}).groupby('month').c.agg(['sum','count'])
raw_sim=yclass[day.year>=2015]
(V/'label_runtime_comparison.json').write_text(json.dumps({'analysis_pandas':pd.__version__,'original_experiment_pandas':json.loads((R/'metadata.json').read_text())['pandas'],'raw_recomputed_vs_stored_label_mismatches':int(np.sum(raw_sim!=stored.truth_price_up.to_numpy())),'confusion_recovery_source':'stored interval truth labels, not recalculated labels; original experiment provenance retained'},indent=2))
conf=[]
for row in monthly.itertuples():
 n1=int(class_counts.loc[row.month,'sum']);n=int(row.n);n0=n-n1;correct=row.Acc*n/100
 if n0==0:tp=round(correct);tn=0
 elif n1==0:tn=round(correct);tp=0
 elif n0==n1:raise ValueError('Equal class counts: monthly metrics alone cannot identify TP/TN; do not invent pooled BA.')
 else:
  tp_float=(correct-2*row.BalAcc/100*n0)/(1-n0/n1);tn_float=correct-tp_float
  assert abs(tp_float-round(tp_float))<1e-5 and abs(tn_float-round(tn_float))<1e-5,(row.month,row.model,n1,tp_float,tn_float)
  tp=int(round(tp_float));tn=int(round(tn_float))
 assert 0<=tp<=n1 and 0<=tn<=n0
 assert abs((tp+tn)/n*100-row.Acc)<1e-8
 ba=np.mean(([tp/n1] if n1 else [])+([tn/n0] if n0 else []))*100
 assert abs(ba-row.BalAcc)<1e-8
 conf.append({'model':row.model,'month':row.month,'n':n,'n1':n1,'n0':n0,'tp':tp,'tn':tn,'MAPE':row.MAPE,'MAE':row.MAE,'Acc':row.Acc})
cm=pd.DataFrame(conf);save(cm,'recovered_monthly_confusion_counts')
strategies=['frozen_selected','periodic_expanding','periodic_sliding','triggered_sliding'];periods=[('development_2015_2024',lambda t:t.month<'2025'),('reserved_2025_2026',lambda t:t.month>='2025'),('full_2015_2026',lambda t:np.ones(len(t),bool))]
perf=[]
for name in strategies+['baseline_1','baseline_7']:
 t=cm[cm.model==name]
 for label,fn in periods:
  q=t.loc[fn(t)];n=q.n.sum();ba=(q.tp.sum()/q.n1.sum()+q.tn.sum()/q.n0.sum())/2*100
  perf.append({'strategy':name,'period':label,'half_hours':int(n),'MAPE':np.average(q.MAPE,weights=q.n),'MAE':np.average(q.MAE,weights=q.n),'Acc':100*(q.tp.sum()+q.tn.sum())/n,'BalAcc':ba,'reg_retrains_total':0 if name.startswith(('frozen','baseline')) else 6,'clf_retrains_total':0 if name.startswith(('frozen','baseline')) else 6})
perf=pd.DataFrame(perf);save(perf,'strategy_metrics_all_periods')
for name in strategies+['baseline_1','baseline_7']:
 a=perf[(perf.strategy==name)&(perf.period=='full_2015_2026')].iloc[0];b=overall.set_index('model').loc[name]
 for metric in ['MAPE','MAE','Acc','BalAcc']:assert abs(a[metric]-b[metric])<1e-8
sel=pd.read_csv(R/'selected_reserved_check.csv').set_index('period')
for period in sel.index:
 a=perf[(perf.strategy=='periodic_expanding')&(perf.period==period)].iloc[0]
 for metric in ['MAPE','MAE','Acc','BalAcc']:assert abs(a[metric]-sel.loc[period,metric])<1e-8
checks['pooled_BalAcc_validated_against_full_metrics_and_selected_interval_predictions']=True
# 关联与月度退化：仅描述，不当因果或显著性检验。
frozen=daily[daily.model=='frozen_selected'].set_index('day');joined=d.join(frozen[['MAPE','Acc']]);assoc=[]
for flag in ['input_alarm','error_alarm']:
 for state,q in joined.groupby(flag):assoc.append({'indicator':flag,'state':state,'days':len(q),'frozen_demand_MAPE':q.MAPE.mean(),'frozen_price_Acc':q.Acc.mean()})
association=pd.DataFrame(assoc);save(association,'alarm_error_association_recomputed')
cross=[]
for (ia,ea),q in joined.groupby(['input_alarm','error_alarm']):cross.append({'input_alarm':ia,'error_alarm':ea,'days':len(q),'MAPE':q.MAPE.mean(),'Acc':q.Acc.mean()})
save(pd.DataFrame(cross),'joint_alarm_states')
yearly=pd.read_csv(R/'yearly_metrics.csv');save(yearly[yearly.model.isin(strategies)],'strategy_yearly_metrics')
# 比较表中的 gain 相对冻结；百分点与相对百分比明确分开。
gains=[]
for period in perf.period.unique():
 q=perf[perf.period==period].set_index('strategy');base=q.loc['frozen_selected']
 for name in strategies[1:]:
  a=q.loc[name];gains.append({'period':period,'strategy':name,'MAPE_reduction_pp':base.MAPE-a.MAPE,'MAPE_relative_reduction_pct':100*(1-a.MAPE/base.MAPE),'MAE_reduction_MW':base.MAE-a.MAE,'BalAcc_gain_pp':a.BalAcc-base.BalAcc})
gain=pd.DataFrame(gains);save(gain,'improvements_vs_frozen')
# 所有输出可追踪到只读输入的哈希；本轮不改仓库、不提交。
paths=[ROOT/'analysis/experiment.py',ROOT/'analysis/plots.py',ROOT/'my_package/model.py',ROOT/'my_package/artifacts/manifest.json']+list(R.glob('*.csv'))+[R/'selection.json',R/'selected_predictions.csv.gz',DATA]
manifest={'local_only':True,'source_repository':str(ROOT),'source_data':str(DATA),'analysis_python':platform.python_version(),'numpy':np.__version__,'pandas':pd.__version__,'files':{str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in paths}}
(V/'source_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
checks={k:bool(v) for k,v in checks.items()};(V/'checks.json').write_text(json.dumps(checks,indent=2));assert all(checks.values()),checks
# compact data for narrative file generation and plotting in a separate process
facts={'detector_summary':summary.assign(first_alarm=summary.first_alarm.astype(str),last_alarm=summary.last_alarm.astype(str)).to_dict('records'),'first_cooldown_eligible':str((pd.Timestamp('2014-12-31')+pd.Timedelta(days=540)).date()),'decision_counts':event.groupby('decision').size().to_dict(),'last_trigger_observed':str((actual[-1]-pd.Timedelta(days=1)).date()),'last_trigger_effective':str(actual[-1].date()),'post_budget_alarm_days':int(((event.observed_day>actual[-1]-pd.Timedelta(days=1))&event.error_alarm).sum()),'post_budget_total_days':int((event.observed_day>actual[-1]-pd.Timedelta(days=1)).sum()),'perf':perf.to_dict('records')}
(V/'facts.json').write_text(json.dumps(facts,ensure_ascii=False,indent=2))
print('CHECKS',json.dumps(checks,indent=2));print('FACTS',json.dumps({k:v for k,v in facts.items() if k!='perf'},indent=2));print(perf.to_string(index=False))
