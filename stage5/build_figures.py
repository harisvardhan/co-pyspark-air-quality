from pathlib import Path
import os,json,shutil
S=Path(__file__).resolve().parent;R=S.parent
os.environ['MPLCONFIGDIR']=str(S/'.cache');os.environ['XDG_CACHE_HOME']=str(S/'.cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import numpy as np
b=json.loads((R/'stage3/runs/baseline_v1/results.json').read_text());f=json.loads((R/'stage4/runs/controlled_v1/final_results.json').read_text())
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
labels=['LR','LR + Hour','Decision tree','Random forest','RF + Hour','GBT + Hour']
fig,ax=plt.subplots(figsize=(10.8,4.4),layout='constrained')
x=np.arange(6)
for policy,off,color in [('random',-.18,'#087e8b'),('chronological',.18,'#d89043')]:
 rows=[q for q in b if q['split_policy']==policy]
 bars=ax.bar(x+off,[q['r2'] for q in rows],.34,label=policy.capitalize(),color=color)
 ax.bar_label(bars,fmt='%.3f',fontsize=9,padding=2)
ax.set_xticks(x,labels);ax.set_ylabel('Test R²');ax.set_ylim(0,1.04);ax.legend(ncol=2,loc='upper center');ax.grid(axis='y',alpha=.15);ax.set_axisbelow(True)
ax.set_title('Stage 3: same model variants, separate frozen split policies',pad=12)
for ext in ['png','svg']:fig.savefig(S/'figures'/f'baseline_r2.{ext}',dpi=190)
plt.close(fig)
fig,ax=plt.subplots(figsize=(11,4.8));ax.set_axis_off()
boxes=[(.02,.62,.27,.24,'Python driver','SparkSession • Py4J\nexplicit schemas and pipeline orchestration'),(.37,.62,.28,.24,'Single local JVM','Spark SQL / DataFrame plans\nML training and two local task threads'),(.74,.62,.24,.24,'Local storage','official raw data\nfrozen CSVs • fitted models'),(.02,.13,.27,.26,'Input contract','6,941 complete cases\nIDs + frozen split flags preserved'),(.37,.13,.28,.26,'Training pipeline','VectorAssembler → MinMaxScaler\n→ regressor; fit on training only'),(.74,.13,.24,.26,'Evidence outputs','predictions + metrics\nconfigs + hashes + logs')]
for xx,yy,w,h,title,body in boxes:
 ax.add_patch(FancyBboxPatch((xx,yy),w,h,boxstyle='round,pad=.012',facecolor='#e9f3f4',edgecolor='#087e8b',lw=1.4,transform=ax.transAxes))
 ax.text(xx+w/2,yy+h-.065,title,ha='center',va='center',fontweight='bold',fontsize=11,transform=ax.transAxes)
 ax.text(xx+w/2,yy+.08,body,ha='center',va='center',fontsize=9,linespacing=1.6,transform=ax.transAxes)
for a,z in [((.30,.74),(.35,.74)),((.67,.74),(.72,.74)),((.30,.26),(.35,.26)),((.67,.26),(.72,.26)),((.51,.60),(.51,.42))]:ax.annotate('',xy=z,xytext=a,xycoords='axes fraction',arrowprops={'arrowstyle':'->','color':'#274451','lw':1.8})
ax.text(.5,.98,'PySpark local[2]: one machine, not a multi-node cluster',ha='center',va='top',fontsize=15,fontweight='bold',transform=ax.transAxes)
ax.text(.5,.015,'2 GiB driver heap • 4 shuffle partitions • 2 input partitions • sequential model fits',ha='center',fontsize=10,transform=ax.transAxes)
for ext in ['png','svg']:fig.savefig(S/'figures'/f'architecture.{ext}',dpi=190,bbox_inches='tight')
plt.close(fig)
for stem in ['matched_test_rmse','validation_candidates']:
 for ext in ['png','svg']:shutil.copyfile(R/f'stage4/runs/controlled_v1/{stem}.{ext}',S/f'figures/{stem}.{ext}')
print('Four figures generated/copied from verified artifacts.')
