import copy
import csv
import json
import math
import os
import unittest
from pathlib import Path

from pyspark.ml import PipelineModel
from pyspark.sql import functions as F
from stage3 import train as base
from stage4 import optimize as app

RUN = app.STAGE / "runs" / os.environ.get("STAGE4_TEST_RUN", "controlled_v1")


def read_csv(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f))


def metrics(rows):
    y = [float(r["co_gt"]) for r in rows]
    p = [float(r["prediction"]) for r in rows]
    avg = math.fsum(y) / len(y)
    mse = math.fsum((a-b)**2 for a,b in zip(y,p)) / len(y)
    return {"mse": mse, "rmse": math.sqrt(mse), "mae": math.fsum(abs(a-b) for a,b in zip(y,p)) / len(y), "r2": 1-mse/(math.fsum((a-avg)**2 for a in y)/len(y))}


class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cfg = app.get_config()
        cls.candidates = json.loads((RUN / "candidate_results.json").read_text())
        cls.final = json.loads((RUN / "final_results.json").read_text())
        cls.rows = read_csv(app.ROOT / "data/prepared/baseline_rows.csv")
        cls.data = {int(r["source_row"]): r for r in cls.rows}
        cls.memberships = read_csv(RUN / "validation_memberships.csv")

    def test_prior_files_unchanged(self):
        self.assertEqual(app.verify_prior()["verified_unchanged_files"], 428)

    def test_frozen_config_unchanged(self):
        self.assertEqual(self.cfg, json.loads((RUN / "frozen_config.json").read_text()))
        self.assertEqual((RUN / "optimize_source.py").read_bytes(), Path(app.__file__).read_bytes())

    def test_bounded_candidate_count_and_control_included(self):
        self.assertEqual(len(self.candidates), 28)
        self.assertEqual(len(read_csv(RUN / "fold_results.csv")), 42)
        self.assertEqual(len(self.final), 4)
        for policy in ("random", "chronological"):
            for family, n in (("GBTRegressor", 8), ("LinearRegression", 6)):
                group = [r for r in self.candidates if r["policy"] == policy and r["model"] == family]
                self.assertEqual(len(group), n)
                control = next(r for r in group if r["stage3_control"])
                self.assertEqual(control["parameters"], base.read_protocol()["model_parameters_planned"][family])

    def test_all_inner_memberships_exclude_outer_test(self):
        for policy in ("random", "chronological"):
            for fold in (1,) if policy == "random" else (1, 2):
                group = [r for r in self.memberships if r["policy"] == policy and int(r["fold"]) == fold]
                train = {int(r["source_row"]) for r in group if r["role"] == "train"}
                validation = {int(r["source_row"]) for r in group if r["role"] == "validation"}
                test = {i for i,r in self.data.items() if r[f"split_{policy}"] == "test"}
                self.assertFalse(train & validation or train & test or validation & test)
                expected = (3331, 1110) if policy == "chronological" and fold == 1 else (4441, 1111)
                self.assertEqual((len(train), len(validation)), expected)
                if policy == "chronological":
                    self.assertLess(max(self.data[i]["timestamp"] for i in train), min(self.data[i]["timestamp"] for i in validation))
                    self.assertLess(max(self.data[i]["timestamp"] for i in validation), min(self.data[i]["timestamp"] for i in test))

    def test_fold_assignment_deterministic_and_outcome_independent(self):
        rows = [dict(r, source_row=int(r["source_row"])) for r in self.rows]
        changed = list(reversed(copy.deepcopy(rows)))
        for r in changed:
            r["co_gt"] = 10000
        for policy in ("random", "chronological"):
            a = app.validation_memberships(rows, policy)
            b = app.validation_memberships(changed, policy)
            self.assertEqual(a,b)
            saved = [dict(r, source_row=int(r["source_row"]), fold=int(r["fold"])) for r in self.memberships if r["policy"] == policy]
            self.assertEqual(a,saved)

    def test_candidate_metrics_and_validation_ids_independently_recomputed(self):
        for result in self.candidates:
            records = read_csv(RUN / f"validation_{result['policy']}_{result['candidate_id']}/predictions.csv")
            expected_ids = {(int(r["fold"]),int(r["source_row"])) for r in self.memberships if r["policy"] == result["policy"] and r["role"] == "validation"}
            actual = [(int(r["fold"]),int(r["source_row"])) for r in records]
            self.assertEqual(set(actual),expected_ids)
            self.assertEqual(len(actual),len(expected_ids))
            for k,v in metrics(records).items():
                self.assertAlmostEqual(v,result[f"validation_{k}"],places=9)

    def test_validation_scalers_learn_only_inner_training_rows(self):
        for result in self.candidates:
            directory = RUN / f"validation_{result['policy']}_{result['candidate_id']}"
            for fold in range(1,result["validation_folds"]+1):
                prep = json.loads((directory / f"fold_{fold}_preprocessing.json").read_text())
                ids = [int(r["source_row"]) for r in self.memberships if r["policy"]==result["policy"] and int(r["fold"])==fold and r["role"]=="train"]
                for i,c in enumerate(prep["features"]):
                    vals = [float(self.data[j][c]) for j in ids]
                    self.assertEqual(min(vals),prep["training_min"][i])
                    self.assertEqual(max(vals),prep["training_max"][i])

    def test_selection_is_validation_only_with_deterministic_ties(self):
        locked = json.loads((RUN / "selection_lock.json").read_text())
        self.assertEqual(locked["candidate_results_sha256"],base.sha(RUN / "candidate_results.json"))
        for selected in locked["selected"]:
            group = [r for r in self.candidates if r["model"]==selected["model"] and r["policy"]==selected["policy"]]
            self.assertEqual(app.choose_candidate(group)["candidate_id"],selected["candidate_id"])
        rows = [{"candidate_id":"a","validation_rmse":1.0,"tie_order":0,"test_rmse":99}, {"candidate_id":"b","validation_rmse":1.0,"tie_order":1,"test_rmse":0}]
        self.assertEqual(app.choose_candidate(rows)["candidate_id"],"a")
        with self.assertRaises(ValueError):
            app.choose_candidate([{"validation_rmse":float('nan')}])

    def test_all_selection_locks_precede_all_final_evaluations(self):
        events = [json.loads(x) for x in (RUN / "events.jsonl").read_text().splitlines()]
        lock = next(i for i,e in enumerate(events) if e["event"] == "all_selections_locked")
        self.assertEqual(sum(e["event"] == "candidate_completed" for e in events[:lock]),28)
        self.assertTrue(all(i>lock for i,e in enumerate(events) if e["event"] in ("final_fit_started","final_evaluated")))

    def test_final_metrics_deltas_and_identical_test_rows(self):
        for r in self.final:
            records = read_csv(RUN / f"final_{r['policy']}_{r['candidate_id']}/predictions.csv")
            baseline = read_csv(app.ROOT / f"stage3/runs/baseline_v1/{r['policy']}_{r['baseline_experiment']}/predictions.csv")
            self.assertEqual([(x['source_row'],x['co_gt']) for x in records],[(x['source_row'],x['co_gt']) for x in baseline])
            self.assertEqual(len(records),1389)
            new, old = metrics(records),metrics(baseline)
            for k in app.METRICS:
                self.assertAlmostEqual(new[k],r[k],places=9)
                self.assertAlmostEqual(new[k]-old[k],r[f'delta_{k}'],places=9)
                self.assertAlmostEqual(100*(new[k]-old[k])/abs(old[k]),r[f'pct_change_{k}'],places=8)

    def test_only_matched_predictors_and_no_target_transforms(self):
        expected = base.read_protocol()['features']+['hour']
        self.assertEqual(self.cfg['features'],expected)
        self.assertFalse(set(expected) & base.FORBIDDEN)
        for r in self.final:
            self.assertEqual(r['features'],expected)
            self.assertTrue(r['test_previously_inspected'])
            self.assertEqual(r['statistical_significance'],'NOT ASSESSED')


class SparkIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark=base.start_spark()
        cls.data=base.load_data(cls.spark,base.read_protocol()).cache()

    @classmethod
    def tearDownClass(cls):
        cls.data.unpersist()
        cls.spark.stop()

    def test_final_models_reload_and_predict_without_target(self):
        final=json.loads((RUN/'final_results.json').read_text())
        for r in final:
            path=RUN/f"final_{r['policy']}_{r['candidate_id']}"
            rows=read_csv(path/'predictions.csv')[:12]
            expected={int(x['source_row']):float(x['prediction']) for x in rows}
            model=PipelineModel.load(str(path/'pipeline_model'))
            pred=model.transform(self.data.filter(F.col('source_row').isin(list(expected))).drop('co_gt')).select('source_row','prediction').collect()
            self.assertEqual(len(pred),len(expected))
            for x in pred:self.assertAlmostEqual(x.prediction,expected[x.source_row],places=10)

    def test_candidate_parameters_are_fixed_and_leakage_rejected(self):
        cfg=app.get_config()
        for candidate in cfg['candidates']:
            stages=app.make_pipeline(candidate).getStages()
            self.assertEqual(stages[0].getInputCols(),cfg['features'])
            for k,v in candidate['parameters'].items():self.assertEqual(base.effective_parameters(stages[-1])[k],v)
        bad=base.read_protocol();bad['features']=bad['features']+['co_gt']
        with self.assertRaises(ValueError):base.build_pipeline(bad,{'model':'LinearRegression','hour':True})


if __name__=='__main__':unittest.main()
