"""Verify saved labels in the original experiment environment; do not change any source result."""
from pathlib import Path
import pandas as pd,numpy as np,json
O=Path(__file__).resolve().parents[1];R=Path('/Users/tangxinxin/Documents/ChatGPT/02-26t3/comp9417-group-project/results')
p=Path('/Users/tangxinxin/研究生-本地/1-1专业课/26-T3-9417/group project/chatGPT/版本1-comp9417_project_kit/data/nem_weather_halfhourly_2010_2026.csv')
df=pd.read_csv(p,index_col=0,parse_dates=True);day=(df.index-pd.Timedelta(minutes=30)).normalize()
th=pd.Series(day-pd.Timedelta(days=1),index=df.index).map(df.nsw_price.groupby(day).mean());truth=(df.nsw_price.to_numpy()>th.to_numpy()).astype(int)
saved=pd.read_csv(R/'selected_predictions.csv.gz');m=day.year>=2015
n=int(np.sum(truth[m]!=saved.truth_price_up.to_numpy()));assert n==0
out={'pandas':pd.__version__,'numpy':np.__version__,'mismatches_against_saved_labels':n,'check':'Original experiment environment label reconstruction matches saved truth exactly.'}
(O/'verification/original_environment_labels.json').write_text(json.dumps(out,indent=2));print(out)
