"""Generate Stage 4 experiment-review tables/charts; no model fitting."""
import argparse
import csv
import importlib.metadata
import json
import os
import platform
from pathlib import Path

STAGE = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(STAGE / ".plot_cache"))
os.environ.setdefault("XDG_CACHE_HOME", str(STAGE / ".plot_cache"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def settings(row):
    p = row["parameters"]
    if row["model"] == "GBTRegressor":
        return f"depth={p['maxDepth']}, rounds={p['maxIter']}, rate={p['stepSize']}, bins={p['maxBins']}, leaf_min={p['minInstancesPerNode']}"
    return f"regParam={p['regParam']}, elasticNet={p['elasticNetParam']}"


def main(run_name):
    out=STAGE/'runs'/run_name
    final=json.loads((out/'final_results.json').read_text())
    candidates=json.loads((out/'candidate_results.json').read_text())
    completion=json.loads((out/'completion.json').read_text())
    if completion['status']!='success' or len(final)!=4:
        raise ValueError('Expected four completed final evaluations')
    plotenv={'python':platform.python_version(),'packages':{p:importlib.metadata.version(p) for p in ['matplotlib','numpy','pillow','contourpy','cycler','fonttools','kiwisolver','packaging','pyparsing','python-dateutil']},'model_environment':'unchanged stage3 virtual environment; plotting runs separately'}
    (out/'plot_environment.json').write_text(json.dumps(plotenv,indent=2)+'\n')
    summary=[]
    for r in final:
        baseline_val=next(c for c in candidates if c['policy']==r['policy'] and c['model']==r['model'] and c['stage3_control'])
        summary.append({**r,'baseline_validation_r2':baseline_val['validation_r2'],'baseline_validation_rmse':baseline_val['validation_rmse'],'validation_rmse_change_from_control':r['validation_rmse']-baseline_val['validation_rmse'],'configuration':settings(r),'runtime_search_plus_final_seconds':r['search_seconds']+r['final_runtime_seconds']})
    with (out/'matched_comparison.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader()
        for r in summary:w.writerow({k:json.dumps(v) if isinstance(v,(list,dict)) else v for k,v in r.items()})
    lines=['# Stage 4 experiment review — controlled optimization','',
           'This is the Stage 4 review record, not the final academic report or presentation. Candidate choices were locked using training-only validation before Stage 4 test evaluation. Stage 3 test scores had already been seen; this evaluation is not completely blind.','',
           '## Matched outcomes','',
           'Each entry compares the same family and split policy with its own Stage 3 baseline, using identical data, 12 predictors, preprocessing policy and 5,552/1,389 outer membership. Validation is an inner random holdout or pooled predictions from two forward chronological windows.','',
           '| Policy / model | Selected | Stage 3 test R² / RMSE | Validation R² / RMSE | Stage 4 test R² / RMSE | ΔR² | ΔRMSE | RMSE change % | Search + final s |',
           '|---|---|---|---|---|---:|---:|---:|---:|']
    for r in summary:
        family='GBT + Hour' if r['model']=='GBTRegressor' else 'LR + Hour'
        lines.append(f"| {r['policy']} / {family} | {r['candidate_id']} | {r['baseline_r2']:.6f} / {r['baseline_rmse']:.6f} | {r['validation_r2']:.6f} / {r['validation_rmse']:.6f} | {r['r2']:.6f} / {r['rmse']:.6f} | {r['delta_r2']:+.6f} | {r['delta_rmse']:+.6f} | {r['pct_change_rmse']:+.2f}% | {r['runtime_search_plus_final_seconds']:.2f} |")
    lines += ['', 'Changes are Stage 4 minus Stage 3: negative RMSE change is favorable. Percentage change uses the absolute baseline metric as denominator. RMSE/MAE are in mg/m³; MSE is in (mg/m³)². R² is dimensionless.','', '## Selected parameters and all requested metrics','',
              '| Policy / candidate | Hyperparameters | Validation MAE / MSE | Test MAE / MSE | Test − validation RMSE | Final fit / full final runtime s |','|---|---|---|---|---:|---|']
    for r in summary:
        lines.append(f"| {r['policy']} / {r['candidate_id']} | {settings(r)} | {r['validation_mae']:.6f} / {r['validation_mse']:.6f} | {r['mae']:.6f} / {r['mse']:.6f} | {r['test_minus_validation_rmse']:+.6f} | {r['final_fit_seconds']:.2f} / {r['final_runtime_seconds']:.2f} |")
    lines += ['','All other hyperparameters remain the frozen Stage 3 choices. GBT seed is 42; LR has no stochastic seed. The inner random holdout uses hashing salt 1042. Full effective parameters, all candidate scores and fold predictions are saved.','', '## Interpretation','']
    for r in summary:
        family='GBT + Hour' if r['model']=='GBTRegressor' else 'LR + Hour'
        if r['pct_change_rmse'] < -1:
            conclusion='The observed RMSE reduction exceeds the predeclared 1% descriptive threshold.'
        elif r['pct_change_rmse'] < -1e-8:
            conclusion='The observed reduction is below the predeclared 1% descriptive threshold.'
        elif abs(r['pct_change_rmse'])<=1e-8:
            conclusion='No meaningful numerical change was observed.'
        else:
            conclusion='Test RMSE is worse than its Stage 3 baseline; validation selection did not transfer to this test set.'
        lines.append(f"- **{r['policy']} {family}:** {conclusion} RMSE changed by {r['pct_change_rmse']:+.2f}%. No post-test configuration replacement was made.")
    lines += ['', 'The 1% criterion is a transparent descriptive rule, not a domain-validated minimum important difference. Statistical significance and population-level reliability are **not assessed**. Validation-to-test gaps also reflect refitting on more rows and different time periods/target distributions; they are not pure overfitting estimates. A validation winner may legitimately do worse on the fixed test set.','',
              f"The complete optimization run took {completion['total_seconds']:.2f} seconds, with {completion['validation_fits']} validation fits and {completion['selected_final_fits']} final fits. Per-family search sums exclude shared Spark startup/data validation. Fits ran sequentially using local[2] and the same 2 GiB JVM heap. Effective settings and software versions are in environment.json.",'',
              '## Scientific limits and provenance','',
              'This remains contemporaneous CO estimation. PT08.S1(CO) is a separate sensor response, not the CO(GT) reference target. Other PT08 sensors and weather inputs require same-time availability. NOx(GT), NO2(GT) and C6H6(GT) require reference-analyzer measurements and restrict real-world deployment. Hour is a timestamp feature. The target and all direct target transformations are excluded. The exact feature list is still a provisional paper approximation.','',
              'Stage 3 test results were previously inspected. Small validation samples, one seed, temporal dependence, complete-case selection, possible drift and repeated test exposure limit conclusions. No uncertainty analysis was used to justify significance. The paper’s best reported R²≈0.921 is not a matched benchmark: its predictors, filtering, normalization, split and learner settings are uncertain. These observations do not establish that the paper has been beaten.','',
              'All earlier project artifacts are hash-checked for preservation. The selection lock precedes every final evaluation in events.jsonl. Learned scalers are independently checked against inner-training ranges and full outer-training ranges as appropriate. Automated tests independently recalculate metrics, verify exact memberships, reject leakage, audit ordering and load saved models. See stage4/verification_summary.json for executed test outcomes.','',
              'Stop after Stage 4 for review. No final academic report or presentation has been started.','']
    (out/'experiment_review.md').write_text('\n'.join(lines))
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    fig,axes=plt.subplots(2,2,figsize=(12,7.2),layout='constrained')
    for i,policy in enumerate(('random','chronological')):
        for j,family in enumerate(('GBTRegressor','LinearRegression')):
            ax=axes[i,j]; group=[r for r in candidates if r['policy']==policy and r['model']==family]
            chosen=next(r['candidate_id'] for r in final if r['policy']==policy and r['model']==family)
            ax.bar([r['candidate_id'] for r in group],[r['validation_rmse'] for r in group],color=['#167d8d' if r['candidate_id']==chosen else '#aab8c3' for r in group])
            ax.set_title(f"{policy.capitalize()} — {'GBT' if j==0 else 'Linear Regression'}")
            ax.set_ylabel('Validation RMSE (mg/m³)');ax.set_xlabel('Frozen candidate ID');ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
    fig.suptitle('Training-only candidate selection\nTeal marks minimum pooled validation RMSE',fontsize=14)
    for suffix in ('png','svg'):fig.savefig(out/f'validation_candidates.{suffix}',dpi=170)
    plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4.5),layout='constrained')
    for ax,policy in zip(axes,('random','chronological')):
        rows=[next(r for r in final if r['policy']==policy and r['model']==family) for family in ('GBTRegressor','LinearRegression')]
        x=np.arange(2);width=.34
        a=ax.bar(x-width/2,[r['baseline_rmse'] for r in rows],width,label='Stage 3',color='#aab8c3')
        b=ax.bar(x+width/2,[r['rmse'] for r in rows],width,label='Stage 4 selected',color='#167d8d')
        ax.bar_label(a,fmt='%.3f',padding=3);ax.bar_label(b,fmt='%.3f',padding=3)
        ax.set_xticks(x,['GBT + Hour','LR + Hour']);ax.set_title(policy.capitalize());ax.set_ylabel('Frozen-test RMSE (mg/m³)');ax.legend(loc='upper right',fontsize=9)
        ax.set_ylim(0,max(r['rmse'] for r in rows)*1.35 if max(r['rmse'] for r in rows)>max(r['baseline_rmse'] for r in rows) else max(r['baseline_rmse'] for r in rows)*1.35)
    fig.suptitle('Matched comparisons on previously inspected test sets\nLower RMSE is better; no significance claim',fontsize=13)
    for suffix in ('png','svg'):fig.savefig(out/f'matched_test_rmse.{suffix}',dpi=170)
    plt.close(fig)
    print(out/'experiment_review.md')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--run-name',default='controlled_v1');main(p.parse_args().run_name)
