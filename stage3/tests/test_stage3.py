"""Meaningful unit, artifact and Spark integration checks; no parameter search."""
import copy
import csv
import json
import math
import os
import unittest
from pathlib import Path

from pyspark.ml import Pipeline, PipelineModel
from pyspark.ml.functions import vector_to_array
from pyspark.sql import functions as F

from stage3 import train as app

RUN = app.ROOT / "stage3/runs" / os.environ.get("STAGE3_TEST_RUN", "baseline_v1")


def csv_rows(path):
    with Path(path).open() as f:
        return list(csv.DictReader(f))


class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.protocol = app.read_protocol()
        cls.results = json.loads((RUN / "results.json").read_text())
        cls.baseline = {int(r["source_row"]): r for r in csv_rows(app.ROOT / "data/prepared/baseline_rows.csv")}

    def test_stage2_files_are_preserved(self):
        self.assertTrue(app.verify_stage2()["all_unchanged"])

    def test_exact_six_supported_variants_per_policy(self):
        expected = {(split, e["id"], e["model"], e["hour"]) for split in ("random", "chronological") for e in self.protocol["experiments"]}
        actual = {(r["split_policy"], r["experiment_id"], r["model"], r["feature_variant"] == "with_hour") for r in self.results}
        self.assertEqual(actual, expected)
        self.assertEqual(len(self.results), 12)
        self.assertTrue(all(r["training_rows"] == 5552 and r["testing_rows"] == 1389 for r in self.results))

    def test_prediction_rows_labels_and_memberships(self):
        for result in self.results:
            with self.subTest(run=result["run_id"]):
                path = RUN / result["run_id"] / "predictions.csv"
                rows = csv_rows(path)
                ids = [int(r["source_row"]) for r in rows]
                expected = {i for i, r in self.baseline.items() if r[f"split_{result['split_policy']}"] == "test"}
                self.assertEqual(len(ids), 1389)
                self.assertEqual(len(set(ids)), len(ids))
                self.assertEqual(set(ids), expected)
                self.assertEqual(app.sha(path), result["predictions_sha256"])
                for row in rows:
                    original = self.baseline[int(row["source_row"])]
                    self.assertEqual(float(row["co_gt"]), float(original["co_gt"]))
                    self.assertEqual(row["timestamp"], original["timestamp"])
                    self.assertEqual(row["split_random"], original["split_random"])
                    self.assertEqual(row["split_chronological"], original["split_chronological"])
                    self.assertTrue(math.isfinite(float(row["prediction"])))

    def test_metrics_independently_recomputed_from_saved_predictions(self):
        for result in self.results:
            rows = csv_rows(RUN / result["run_id"] / "predictions.csv")
            y = [float(r["co_gt"]) for r in rows]
            pred = [float(r["prediction"]) for r in rows]
            n, mean = len(y), math.fsum(y) / len(y)
            sse = math.fsum((a - b) ** 2 for a, b in zip(y, pred))
            sst = math.fsum((a - mean) ** 2 for a in y)
            expected = {"r2": 1 - sse / sst, "mse": sse / n, "rmse": math.sqrt(sse / n), "mae": math.fsum(abs(a - b) for a, b in zip(y, pred)) / n, "mape_pct": 100 * math.fsum(abs((a - b) / a) for a, b in zip(y, pred) if a != 0) / sum(a != 0 for a in y)}
            for metric, value in expected.items():
                self.assertAlmostEqual(value, result[metric], places=9, msg=f"{result['run_id']} {metric}")

    def test_scaler_extrema_come_only_from_training_rows(self):
        for result in self.results:
            prep = json.loads((RUN / result["run_id"] / "preprocessing.json").read_text())
            rows = [r for r in self.baseline.values() if r[f"split_{result['split_policy']}"] == "train"]
            for i, feature in enumerate(prep["features_in_order"]):
                values = [float(r[feature]) for r in rows]
                self.assertEqual(min(values), prep["training_min"][i])
                self.assertEqual(max(values), prep["training_max"][i])
            self.assertNotIn("co_gt", prep["features_in_order"])
            self.assertFalse(prep["target_scaled"])

    def test_paper_comparison_reports_only_verified_metrics(self):
        rows = json.loads((RUN / "paper_comparison.json").read_text())
        self.assertEqual(len(rows), 6)
        for row in rows:
            paper = next(e["paper"] for e in self.protocol["experiments"] if e["id"] == row["experiment_id"])
            self.assertIsNone(row["paper_mse"])
            self.assertEqual(row["paper_mse_status"], "NOT REPORTED")
            for metric, value in paper.items():
                self.assertEqual(row[f"paper_{metric}"], value)
            self.assertIn("CONTEXT ONLY", row["comparison_status"])

    def test_stochastic_parameters_match_frozen_protocol(self):
        for result in self.results:
            self.assertEqual(result["seed"], 42)
            for key, value in self.protocol["model_parameters_planned"][result["model"]].items():
                self.assertEqual(result["hyperparameters"][key], value)
            if result["model"] != "LinearRegression":
                self.assertEqual(result["estimator_seed"], 42)
            else:
                self.assertIsNone(result["estimator_seed"])


class SparkTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.spark = app.start_spark()
        cls.protocol = app.read_protocol()
        cls.data = app.load_data(cls.spark, cls.protocol).cache()
        cls.data.count()

    @classmethod
    def tearDownClass(cls):
        cls.data.unpersist()
        cls.spark.stop()

    def test_frozen_split_integrity_and_types(self):
        result = app.validate_data(self.data, self.protocol)
        self.assertEqual(result["rows"], 6941)
        self.assertEqual(len(result["partitions"]), 4)

    def test_split_label_tampering_fails_even_with_same_counts(self):
        train_id = self.data.filter(F.col("split_random") == "train").agg(F.min("source_row")).first()[0]
        test_id = self.data.filter(F.col("split_random") == "test").agg(F.min("source_row")).first()[0]
        changed = self.data.withColumn("split_random", F.when(F.col("source_row") == train_id, "test").when(F.col("source_row") == test_id, "train").otherwise(F.col("split_random")))
        with self.assertRaisesRegex(ValueError, "Frozen split membership"):
            app.validate_data(changed, self.protocol)

    def test_missing_target_and_invalid_hour_fail(self):
        for name, value in (("co_gt", F.lit(None).cast("double")), ("hour", F.lit(24))):
            with self.subTest(column=name):
                with self.assertRaisesRegex(ValueError, "invalid Hour"):
                    app.validate_data(self.data.withColumn(name, value), self.protocol)

    def test_target_identifier_and_unapproved_feature_leakage_rejected(self):
        for feature in ("co_gt", "source_row", "timestamp", "split_random", "split_chronological", "split_key", "target_copy"):
            protocol = copy.deepcopy(self.protocol)
            protocol["features"].append(feature)
            with self.subTest(feature=feature), self.assertRaises(ValueError):
                app.build_pipeline(protocol, protocol["experiments"][0])

    def test_configuration_deterministic_ignoring_generated_uids(self):
        for experiment in self.protocol["experiments"]:
            a = app.build_pipeline(self.protocol, experiment).getStages()
            b = app.build_pipeline(self.protocol, experiment).getStages()
            self.assertEqual([app.effective_parameters(s) for s in a], [app.effective_parameters(s) for s in b])

    def test_metrics_known_values(self):
        predictions = self.spark.createDataFrame([(1.0, 1.0), (2.0, 2.0), (3.0, 4.0)], ["co_gt", "prediction"])
        result = app.evaluate(predictions)
        self.assertAlmostEqual(result["mse"], 1 / 3)
        self.assertAlmostEqual(result["mae"], 1 / 3)
        self.assertAlmostEqual(result["rmse"], math.sqrt(1 / 3))
        self.assertAlmostEqual(result["r2"], 0.5)
        self.assertAlmostEqual(result["mape_pct"], 100 / 9)

    def test_metric_zero_target_and_constant_label_rules(self):
        result = app.evaluate(self.spark.createDataFrame([(0.0, 2.0), (1.0, 2.0)], ["co_gt", "prediction"]))
        self.assertEqual(result["mape_excluded_zero_targets"], 1)
        self.assertAlmostEqual(result["mape_pct"], 100)
        self.assertAlmostEqual(result["mse"], 2.5)
        constant = app.evaluate(self.spark.createDataFrame([(2.0, 1.0), (2.0, 3.0)], ["co_gt", "prediction"]))
        self.assertIsNone(constant["r2"])

    def test_nonfinite_predictions_fail(self):
        bad = self.spark.createDataFrame([(1.0, float("inf"))], ["co_gt", "prediction"])
        with self.assertRaisesRegex(ValueError, "Invalid labels/predictions"):
            app.evaluate(bad)

    def test_preprocessing_does_not_learn_test_outlier_or_scale_target(self):
        columns = ["co_gt"] + self.protocol["features"]
        train = self.spark.createDataFrame([tuple([7.0] + [float(i)] * 11) for i in (0, 10)], columns)
        test = self.spark.createDataFrame([tuple([999.0] + [1000.0] * 11)], columns)
        preprocessing = Pipeline(stages=app.build_pipeline(self.protocol, self.protocol["experiments"][0]).getStages()[:2]).fit(train)
        observed = preprocessing.transform(test).select("co_gt", vector_to_array("features").alias("values")).first()
        self.assertEqual(observed.co_gt, 999.0)
        self.assertTrue(all(x == 100.0 for x in observed.values))

    def test_saved_pipelines_all_four_families_predict_expected_values_without_labels(self):
        for experiment_id in ("E1", "E3", "E4", "E6"):
            with self.subTest(experiment=experiment_id):
                directory = RUN / f"random_{experiment_id}"
                expected = {int(r["source_row"]): float(r["prediction"]) for r in csv_rows(directory / "predictions.csv")[:12]}
                model = PipelineModel.load(str(directory / "pipeline_model"))
                # Removing label entirely tests that inference depends only on approved predictors.
                selected = self.data.filter(F.col("source_row").isin(list(expected))).drop("co_gt")
                actual = model.transform(selected).select("source_row", "prediction").collect()
                self.assertEqual(len(actual), len(expected))
                for row in actual:
                    self.assertAlmostEqual(row.prediction, expected[row.source_row], places=10)

    def test_same_seed_random_forest_refit_reproduces_predictions(self):
        experiment = next(e for e in self.protocol["experiments"] if e["id"] == "E4")
        model = app.build_pipeline(self.protocol, experiment).fit(self.data.filter(F.col("split_random") == "train"))
        rows = model.transform(self.data.filter(F.col("split_random") == "test")).select("source_row", "prediction").collect()
        expected = {int(r["source_row"]): float(r["prediction"]) for r in csv_rows(RUN / "random_E4/predictions.csv")}
        for row in rows:
            self.assertAlmostEqual(row.prediction, expected[row.source_row], places=10)


if __name__ == "__main__":
    unittest.main()
