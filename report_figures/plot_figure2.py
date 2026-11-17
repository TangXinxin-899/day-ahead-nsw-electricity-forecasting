"""Figure 2: monthly frozen-model demand MAPE and price accuracy with both 95% intervals.

Usage: python report_figures/plot_figure2.py [results_dir] [output_dir]
Reads results/monthly_metrics_ci.csv only; writes monthly-intervals.pdf and .png next to this script.
"""
import os,sys,tempfile
os.environ.setdefault('MPLCONFIGDIR',os.path.join(tempfile.gettempdir(),'comp9417-fig2-mpl'))
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D

HERE=Path(__file__).resolve().parent
R=Path(sys.argv[1]) if len(sys.argv)>1 else HERE.parent/'results';OUT=Path(sys.argv[2]) if len(sys.argv)>2 else HERE
OUT.mkdir(parents=True,exist_ok=True)
m=pd.read_csv(R/'monthly_metrics_ci.csv');m['date']=pd.to_datetime(m.month)+pd.Timedelta(days=14)
plt.rcParams.update({'font.size':8,'axes.titlesize':8.5,'axes.labelsize':8,'xtick.labelsize':7.5,'ytick.labelsize':7.5,
                     'legend.fontsize':7.5,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
DAY='#9ecae1';IID='#e6550d';BASE='#9a9a9a'
models=[('frozen_linear','(a) Frozen linear: Ridge / logistic regression'),
        ('frozen_tree','(b) Frozen tree: HistGradientBoosting')]
rows=[('MAPE','Demand MAPE (%)'),('Acc','Price accuracy (%)')]
fig,axs=plt.subplots(2,2,figsize=(7.0,4.7),sharex=True,sharey='row')
base=m[m.model=='baseline_1']
for j,(name,title) in enumerate(models):
    t=m[m.model==name]
    for i,(metric,label) in enumerate(rows):
        ax=axs[i,j]
        ax.fill_between(t.date,t[metric+'_day_lo'],t[metric+'_day_hi'],color=DAY,lw=0,step='mid')
        ax.fill_between(t.date,t[metric+'_iid_lo'],t[metric+'_iid_hi'],color=IID,alpha=.55,lw=0,step='mid')
        ax.plot(t.date,t[metric],color='black',lw=.6,drawstyle='steps-mid')
        ax.plot(base.date,base[metric],color=BASE,lw=.6,ls=(0,(2,1.5)),drawstyle='steps-mid')
        ax.grid(axis='y',alpha=.25,lw=.5)
        if i==0:ax.set_title(title,loc='left')
        if j==0:ax.set_ylabel(label)
for ax in axs[1]:ax.set_xlabel('Forecast month (AEST)')
handles=[Line2D([],[],color='black',lw=.8,label='Monthly value'),
         Patch(color=DAY,label='95% whole-day block bootstrap (1,000 draws)'),
         Patch(color=IID,alpha=.55,label='95% independent half-hours (normal approx.)'),
         Line2D([],[],color=BASE,lw=.8,ls=(0,(2,1.5)),label='Same half-hour yesterday baseline')]
fig.legend(handles=handles,loc='lower center',ncol=2,frameon=False,bbox_to_anchor=(.5,-.005))
fig.tight_layout(rect=(0,.08,1,1),h_pad=.6,w_pad=.8)
for ext in ('pdf','png'):fig.savefig(OUT/f'monthly-intervals.{ext}',dpi=300,bbox_inches='tight')
print('Saved',OUT/'monthly-intervals.pdf')
