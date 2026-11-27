"""Read-only scientific verification; never starts Spark or fits models."""
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'stage5/evidence'

def read(path):
    return json.loads((ROOT/path).read_text())

def csvread(path):
    with (ROOT/path).open() as f:return list(csv.DictReader(f))

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def metrics(rows):
    y=[float(x['co_gt']) for x in rows];p=[float(x['prediction']) for x in rows]
    assert all(math.isfinite(x) for x in y+p)
    n=len(y);mean=math.fsum(y)/n;mse=math.fsum((a-b)**2 for a,b in zip(y,p))/n
    return {'r2':1-mse/(math.fsum((a-mean)**2 for a in y)/n),'mse':mse,'rmse':math.sqrt(mse),'mae':math.fsum(abs(a-b) for a,b in zip(y,p))/n}

def check_values(a,b,prefix=''):
    for k,v in b.items():assert math.isclose(a[prefix+k],v,rel_tol=1e-8,abs_tol=1e-10),(k,a[prefix+k],v)

def check_model(directory,features,params):
    stages=directory/'pipeline_model/stages'
    metadata=[]
    for p in sorted(stages.glob('*/metadata/part-*')):
        metadata.append(json.loads(p.read_text()))
    assert len(metadata)==3
    assert metadata[0]['paramMap']['inputCols']==features
    assert metadata[1]['paramMap']['min']==0 and metadata[1]['paramMap']['max']==1
    assert metadata[2]['paramMap']['labelCol']=='co_gt'
    for k,v in params.items():assert metadata[2]['paramMap'][k]==v,(directory,k)

def main():
    prior=read('stage5/evidence/prior_preservation.json')
    for name,sha in prior.items():assert digest(ROOT/name)==sha,name
    protocol=read('config/baseline_protocol.json');manifest=read('reports/dataset_manifest.json')
    data={int(x['source_row']):x for x in csvread('data/prepared/baseline_rows.csv')}
    assert len(data)==6941
    assert not set(protocol['features']) & {'co_gt','source_row','timestamp','split_key','split_random','split_chronological'}
    for policy in ['random','chronological']:
        sets={role:{i for i,r in data.items() if r[f'split_{policy}']==role} for role in ['train','test']}
        assert len(sets['train'])==5552 and len(sets['test'])==1389 and not sets['train'] & sets['test']
        for role,ids in sets.items():
            expected=next(x for x in manifest['split_summary'] if x['cohort']=='baseline' and x['split']==policy and x['partition']==role)
            assert hashlib.sha256('\n'.join(map(str,sorted(ids))).encode()).hexdigest()==expected['source_row_membership_sha256']
    stage3=read('stage3/runs/baseline_v1/results.json');stage4=read('stage4/runs/controlled_v1/final_results.json')
    expected=[(.9205,.3978,4),(.92212,.39361,5),(.8839,.4806,4),(.9034,.4384,4),(.9040,.4371,4),(.90825,.42722,5)]
    for i,(r2,rmse,precision) in enumerate(expected,1):
        r=next(r for r in stage3 if r['run_id']==f'random_E{i}')
        assert round(r['r2'],precision)==r2 and round(r['rmse'],precision)==rmse
    expected4=[('random','GBTRegressor',.91936,.40052),('chronological','GBTRegressor',.84309,.51812),('random','LinearRegression',.91686,None),('chronological','LinearRegression',.88362,None)]
    for policy,family,r2,rmse in expected4:
        r=next(r for r in stage4 if r['policy']==policy and r['model']==family)
        assert round(r['r2'],5)==r2
        if rmse is not None:assert round(r['rmse'],5)==rmse
    for experiment,r2,rmse in [('E2',.88687,None),('E6',.83534,.53076)]:
        r=next(r for r in stage3 if r['run_id']==f'chronological_{experiment}')
        assert round(r['r2'],5)==r2
        if rmse is not None:assert round(r['rmse'],5)==rmse
    checks=0
    for stage,results in [(3,stage3),(4,stage4)]:
        for r in results:
            policy=r['split_policy'] if stage==3 else r['policy']
            directory=ROOT/(f"stage3/runs/baseline_v1/{r['run_id']}" if stage==3 else f"stage4/runs/controlled_v1/final_{policy}_{r['candidate_id']}")
            rows=csvread(directory/'predictions.csv')
            assert len(rows)==1389
            assert {int(x['source_row']) for x in rows}=={i for i,x in data.items() if x[f'split_{policy}']=='test'}
            assert all(float(x['co_gt'])==float(data[int(x['source_row'])]['co_gt']) for x in rows)
            check_values(r,metrics(rows))
            features=protocol['features']+(['hour'] if stage==4 or r['feature_variant']=='with_hour' else [])
            check_model(directory,features,r['requested_hyperparameters'] if stage==3 else r['parameters'])
            prep=json.loads((directory/'preprocessing.json').read_text())
            for i,c in enumerate(features):
                vals=[float(x[c]) for x in data.values() if x[f'split_{policy}']=='train']
                assert min(vals)==prep['training_min'][i] and max(vals)==prep['training_max'][i]
            if stage==4:
                old=next(x for x in stage3 if x['split_policy']==policy and x['model']==r['model'] and x['feature_variant']=='with_hour')
                for k in ['r2','rmse','mae','mse']:
                    assert math.isclose(r[f'delta_{k}'],r[k]-old[k],abs_tol=1e-12)
            checks+=1
    candidates=read('stage4/runs/controlled_v1/candidate_results.json')
    folds=csvread('stage4/runs/controlled_v1/validation_memberships.csv')
    for r in candidates:
        d=Path(f"stage4/runs/controlled_v1/validation_{r['policy']}_{r['candidate_id']}")
        rows=csvread(d/'predictions.csv');check_values(r,metrics(rows),'validation_')
        assert all(data[int(x['source_row'])][f"split_{r['policy']}"]=='train' for x in rows)
        expected_ids={(int(x['fold']),int(x['source_row'])) for x in folds if x['policy']==r['policy'] and x['role']=='validation'}
        assert {(int(x['fold']),int(x['source_row'])) for x in rows}==expected_ids
        assert len(rows)==len(expected_ids)
        assert all(float(x['co_gt'])==float(data[int(x['source_row'])]['co_gt']) for x in rows)
        for fold in range(1,r['validation_folds']+1):
            train=[int(x['source_row']) for x in folds if x['policy']==r['policy'] and int(x['fold'])==fold and x['role']=='train']
            valid=[int(x['source_row']) for x in folds if x['policy']==r['policy'] and int(x['fold'])==fold and x['role']=='validation']
            assert not set(train)&set(valid)
            assert all(data[i][f"split_{r['policy']}"]=='train' for i in train+valid)
            if r['policy']=='chronological':assert max(data[i]['timestamp'] for i in train)<min(data[i]['timestamp'] for i in valid)
            prep=read(d/f'fold_{fold}_preprocessing.json')
            for i,c in enumerate(prep['features']):
                assert min(float(data[j][c]) for j in train)==prep['training_min'][i]
                assert max(float(data[j][c]) for j in train)==prep['training_max'][i]
    lock=read('stage4/runs/controlled_v1/selection_lock.json')
    assert lock['candidate_results_sha256']==digest(ROOT/'stage4/runs/controlled_v1/candidate_results.json')
    for choice in lock['selected']:
        eligible=[r for r in candidates if r['policy']==choice['policy'] and r['model']==choice['model']]
        assert choice['validation_rmse']==min(r['validation_rmse'] for r in eligible)
    events=[json.loads(x) for x in (ROOT/'stage4/runs/controlled_v1/events.jsonl').read_text().splitlines()]
    pos=next(i for i,x in enumerate(events) if x['event']=='all_selections_locked')
    assert all(i>pos for i,x in enumerate(events) if x['event']=='final_evaluated')
    # Check paper metric table against its frozen, previously verified transcription.
    assert protocol['paper']['reported_best_r2']==.921
    assert read('references/provenance.json')['research_paper.pdf']['sha256']==digest(ROOT/'references/research_paper.pdf')
    for name,sha in prior.items():assert digest(ROOT/name)==sha,name
    result={'status':'PASS','user_summary_matches':True,'prior_artifacts_unchanged':len(prior),'held_out_result_sets_recomputed':checks,'candidate_validation_sets_recomputed':len(candidates),'fitted_pipeline_metadata_verified':checks,'all_scaler_ranges_verified':True,'frozen_membership_verified':True,'selection_lock_order_verified':True,'source_paper_hash_verified':True,'training_or_tuning_performed':False,'serious_inconsistencies_found':[], 'limitations':['Provisional paper predictors/settings','Contemporaneous estimation, not future forecasting','Previously inspected test sets','No uncertainty analysis or cluster scalability benchmark']}
    (OUT/'scientific_verification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
