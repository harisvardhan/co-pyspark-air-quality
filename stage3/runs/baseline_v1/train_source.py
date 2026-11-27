"""Train the six frozen, PROVISIONAL paper configurations without tuning."""
from __future__ import annotations

import argparse
import csv
import hashlib
import importlib.metadata
import json
import math
import os
import platform
import re
import subprocess
import sys
import time
import traceback
from datetime import datetime, timezone
from functools import reduce
from pathlib import Path

from pyspark import StorageLevel
from pyspark.ml import Pipeline
from pyspark.ml.evaluation import RegressionEvaluator
from pyspark.ml.feature import MinMaxScaler, VectorAssembler
from pyspark.ml.regression import (
    DecisionTreeRegressor, GBTRegressor, LinearRegression, RandomForestRegressor,
)
from pyspark.sql import SparkSession, functions as F, types as T

ROOT = Path(__file__).resolve().parents[1]
CLASSES = {cls.__name__: cls for cls in (LinearRegression, DecisionTreeRegressor, RandomForestRegressor, GBTRegressor)}
FORBIDDEN = {"co_gt", "CO(GT)", "label", "prediction", "source_row", "timestamp", "split_key", "split_random", "split_chronological", "nmhc_gt"}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_json(path, obj):
    Path(path).write_text(json.dumps(obj, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def read_protocol():
    return json.loads((ROOT / "config/baseline_protocol.json").read_text())


def verify_stage2():
    expected = json.loads((ROOT / "stage3/stage2_preservation.json").read_text())
    mismatches = [name for name, digest in expected.items() if not (ROOT / name).is_file() or sha(ROOT / name) != digest]
    if mismatches:
        raise ValueError(f"Stage 2 preservation check failed: {mismatches}")
    return {"files_verified": len(expected), "all_unchanged": True}


def config():
    value = json.loads((ROOT / "stage3/config.json").read_text())
    if value["stage2_protocol_sha256"] != sha(ROOT / "config/baseline_protocol.json"):
        raise ValueError("Frozen Stage 2 protocol changed")
    if importlib.metadata.version("pyspark") != value["pyspark_version"]:
        raise ValueError("Use the pinned PySpark version in stage3/requirements-lock.txt")
    return value


def start_spark(settings=None):
    settings = settings or config()
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")
    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable
    # Set before the JVM starts. Do not rely on setting heap size after getOrCreate.
    os.environ.setdefault("PYSPARK_SUBMIT_ARGS", "--driver-memory 2g pyspark-shell")
    builder = SparkSession.builder.master(settings["master"]).appName("CO-Stage3-Untuned-Baselines")
    for name, value in settings["spark_conf"].items():
        builder = builder.config(name, str(value))
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("WARN")
    if spark.version != settings["pyspark_version"]:
        raise ValueError("Spark JVM and PySpark versions differ")
    return spark


def feature_columns(protocol, experiment):
    features = protocol["features"] + (["hour"] if experiment["hour"] else [])
    if len(set(features)) != len(features) or FORBIDDEN.intersection(features):
        raise ValueError("Duplicate or forbidden predictor: target/identifier/split leakage")
    expected = read_protocol()["features"] + (["hour"] if experiment["hour"] else [])
    if features != expected:
        raise ValueError("Predictors differ from the frozen feature whitelist")
    return features


def membership_hash(ids):
    return hashlib.sha256("\n".join(map(str, sorted(ids))).encode()).hexdigest()


def load_data(spark, protocol):
    manifest = json.loads((ROOT / "reports/dataset_manifest.json").read_text())
    path = ROOT / "data/prepared/baseline_rows.csv"
    if sha(path) != manifest["artifacts"]["data/prepared/baseline_rows.csv"]["sha256"]:
        raise ValueError("Prepared baseline file hash mismatch")
    schema = T.StructType([
        T.StructField("source_row", T.IntegerType()), T.StructField("timestamp", T.StringType()),
        T.StructField("hour", T.IntegerType()), T.StructField("co_gt", T.DoubleType()),
        *[T.StructField(c, T.DoubleType()) for c in protocol["features"]],
        T.StructField("split_key", T.StringType()), T.StructField("split_random", T.StringType()),
        T.StructField("split_chronological", T.StringType()),
    ])
    frame = (spark.read.option("header", True).option("mode", "FAILFAST")
             .option("enforceSchema", False).schema(schema).csv(str(path))
             .withColumn("timestamp", F.to_timestamp_ntz("timestamp", F.lit("yyyy-MM-dd HH:mm:ss"))))
    # Frozen file membership is unchanged. Hash partitioning and sorting only fix
    # execution order/partition layout for the stochastic learners.
    return frame.repartition(2, "source_row").sortWithinPartitions("source_row")


def validate_data(frame, protocol):
    expected_columns = ["source_row", "timestamp", "hour", "co_gt"] + protocol["features"] + ["split_key", "split_random", "split_chronological"]
    if frame.columns != expected_columns:
        raise ValueError("Unexpected columns/order")
    numeric = ["co_gt"] + protocol["features"]
    if any(not isinstance(frame.schema[c].dataType, T.DoubleType) for c in numeric):
        raise ValueError("Target/predictors must be double")
    if not isinstance(frame.schema["timestamp"].dataType, T.TimestampNTZType):
        raise ValueError("Source timestamps must preserve wall-clock time")
    if not isinstance(frame.schema["hour"].dataType, T.IntegerType):
        raise ValueError("Hour must be integer")
    invalid = [F.col(c).isNull() for c in frame.columns]
    invalid += [F.isnan(c) | (F.abs(F.col(c)) == float("inf")) | (F.col(c) == -200) for c in numeric]
    invalid += [~F.col("hour").between(0, 23), F.hour("timestamp") != F.col("hour"), F.col("source_row") <= 0]
    invalid += [~F.col(c).isin("train", "test") for c in ("split_random", "split_chronological")]
    if frame.filter(reduce(lambda a, b: a | b, invalid)).limit(1).count():
        raise ValueError("Null, nonfinite, sentinel, invalid Hour or invalid split label")
    totals = frame.agg(F.count("*").alias("n"), F.countDistinct("source_row").alias("ids"), F.countDistinct("timestamp").alias("times")).first()
    if tuple(totals) != (6941, 6941, 6941):
        raise ValueError(f"Unexpected count/duplicates: {totals}")
    manifest = json.loads((ROOT / "reports/dataset_manifest.json").read_text())
    validation = {"rows": totals.n, "null_or_invalid_values": 0, "unique_ids": totals.ids, "unique_timestamps": totals.times, "schema": frame.schema.jsonValue(), "partitions": []}
    for split in ("random", "chronological"):
        sets, bounds = {}, {}
        for partition in ("train", "test"):
            selected = frame.filter(F.col(f"split_{split}") == partition)
            ids = [r.source_row for r in selected.select("source_row").collect()]
            expected = next(x for x in manifest["split_summary"] if x["cohort"] == "baseline" and x["split"] == split and x["partition"] == partition)
            if len(ids) != expected["rows"] or membership_hash(ids) != expected["source_row_membership_sha256"]:
                raise ValueError(f"Frozen split membership changed: {split}/{partition}")
            bound = selected.agg(F.min("timestamp"), F.max("timestamp")).first()
            bounds[partition] = bound
            sets[partition] = set(ids)
            validation["partitions"].append({"split": split, "partition": partition, "rows": len(ids), "membership_sha256": membership_hash(ids), "first_timestamp": bound[0].isoformat(), "last_timestamp": bound[1].isoformat()})
        if sets["train"] & sets["test"] or len(sets["train"] | sets["test"]) != totals.n:
            raise ValueError("Train/test partition overlap or omitted rows")
        if split == "chronological" and bounds["train"][1] >= bounds["test"][0]:
            raise ValueError("Chronological train/test order violated")
    return validation


def build_pipeline(protocol, experiment):
    features = feature_columns(protocol, experiment)
    assembler = VectorAssembler(inputCols=features, outputCol="raw_features", handleInvalid="error")
    scaler = MinMaxScaler(inputCol="raw_features", outputCol="features", min=0.0, max=1.0)
    estimator = CLASSES[experiment["model"]](labelCol="co_gt", featuresCol="features", predictionCol="prediction", **protocol["model_parameters_planned"][experiment["model"]])
    return Pipeline(stages=[assembler, scaler, estimator])


def effective_parameters(component):
    return {p.name: value for p, value in component.extractParamMap().items()}


def evaluate(predictions):
    invalid = reduce(lambda a, b: a | b, [F.col(c).isNull() | F.isnan(c) | (F.abs(F.col(c)) == float("inf")) for c in ("co_gt", "prediction")])
    if predictions.filter(invalid).limit(1).count():
        raise ValueError("Invalid labels/predictions; cannot report metrics")
    error = F.col("co_gt") - F.col("prediction")
    stats = predictions.agg(F.count("*").alias("n"), F.avg(error * error).alias("mse"), F.avg(F.abs(error)).alias("mae"), F.var_pop("co_gt").alias("variance"), F.avg(F.when(F.col("co_gt") != 0, F.abs(error / F.col("co_gt")))).alias("mape"), F.sum(F.when(F.col("co_gt") == 0, 1).otherwise(0)).alias("zero_targets"), F.sum(F.when(F.col("prediction") < 0, 1).otherwise(0)).alias("negative_predictions")).first()
    if stats.n == 0:
        raise ValueError("Empty evaluation set")
    metrics = {"r2": None if stats.variance == 0 else 1.0 - stats.mse / stats.variance, "mse": stats.mse, "rmse": math.sqrt(stats.mse), "mae": stats.mae, "mape_pct": None if stats.mape is None else 100 * stats.mape, "mape_excluded_zero_targets": stats.zero_targets, "negative_predictions": stats.negative_predictions, "prediction_rows": stats.n}
    # Independent Spark ML evaluator cross-check of the explicit aggregate formula.
    for name in ("r2", "rmse", "mae", "mse"):
        if metrics[name] is not None:
            value = RegressionEvaluator(labelCol="co_gt", predictionCol="prediction", metricName=name).evaluate(predictions)
            if not math.isclose(value, metrics[name], rel_tol=1e-9, abs_tol=1e-10):
                raise ValueError(f"Metric cross-check failed: {name}")
    return metrics


def save_rows(path, rows):
    if not rows:
        return
    columns = list(rows[0])
    with Path(path).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else v for k, v in row.items()})


def record_environment(spark, settings):
    java = subprocess.run(["java", "-version"], text=True, capture_output=True, check=True)
    return {"platform": platform.platform(), "python": platform.python_version(), "python_executable": sys.executable,
            "java": java.stderr.strip(), "spark_jvm_version": spark.version,
            "packages": {x: importlib.metadata.version(x) for x in ("pyspark", "py4j", "pandas", "numpy", "openpyxl")},
            "master": spark.sparkContext.master, "default_parallelism": spark.sparkContext.defaultParallelism,
            "spark_conf": {key: spark.sparkContext.getConf().get(key) for key in settings["spark_conf"]},
            "jvm_max_heap_bytes": int(spark.sparkContext._jvm.java.lang.Runtime.getRuntime().maxMemory()),
            "driver_memory_note": "2 GiB JVM heap; total JVM/Python/native memory may exceed heap", "scope": "Cloud runtime, not inspection of user laptop"}


def make_comparison(results, protocol):
    output = []
    for row in results:
        if row["split_policy"] != "random":
            continue
        paper = next(e["paper"] for e in protocol["experiments"] if e["id"] == row["experiment_id"])
        item = {"experiment_id": row["experiment_id"], "model": row["model"], "feature_variant": row["feature_variant"], "comparison_status": "CONTEXT ONLY: provisional approximation, not controlled exact replication", "paper_metric_source": "publisher PDF section 5.1; verified against supplied report", "paper_split_policy": "NOT REPORTED; only 80:20 stated"}
        for metric in ("r2", "rmse", "mae", "mse", "mape_pct"):
            item[f"observed_{metric}"] = row[metric]
            item[f"paper_{metric}"] = paper.get(metric)
            item[f"paper_{metric}_status"] = "VERIFIED REPORTED" if metric in paper else "NOT REPORTED"
        output.append(item)
    return output


def run(args):
    verify_stage2()
    settings, protocol = config(), read_protocol()
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", args.run_name):
        raise ValueError("Run name must contain only letters, numbers, underscores and hyphens")
    output = ROOT / "stage3/runs" / args.run_name
    output.mkdir(parents=True, exist_ok=False)  # Never replace an existing run.
    started = time.perf_counter()
    write_json(output / "run_config.json", {"stage3": settings, "stage2_protocol": protocol, "selected_splits": args.splits, "started_at_utc": datetime.now(timezone.utc).isoformat(), "train_script_sha256": sha(__file__), "baseline_sha256": sha(ROOT / "data/prepared/baseline_rows.csv"), "stage2_preservation": verify_stage2()})
    (output / "train_source.py").write_bytes(Path(__file__).read_bytes())
    results, controls = [], []
    spark = None

    def log(event, **values):
        entry = {"event": event, "time_utc": datetime.now(timezone.utc).isoformat(), **values}
        with (output / "events.jsonl").open("a") as handle:
            handle.write(json.dumps(entry, sort_keys=True, allow_nan=False) + "\n")
        print(json.dumps(entry, allow_nan=False), flush=True)

    try:
        spark = start_spark(settings)
        write_json(output / "environment.json", record_environment(spark, settings))
        frame = load_data(spark, protocol).persist(StorageLevel.MEMORY_AND_DISK)
        validation = validate_data(frame, protocol)
        write_json(output / "data_validation.json", validation)
        log("validated", rows=validation["rows"], frozen_memberships_verified=True)
        for split in args.splits:
            train = frame.filter(F.col(f"split_{split}") == "train").persist(StorageLevel.MEMORY_AND_DISK)
            test = frame.filter(F.col(f"split_{split}") == "test").persist(StorageLevel.MEMORY_AND_DISK)
            train_n, test_n = train.count(), test.count()
            mean = train.agg(F.avg("co_gt")).first()[0]
            controls.append({"split_policy": split, "model": "training_mean_constant", "training_rows": train_n, "testing_rows": test_n, "constant_prediction": mean, "experiment_classification": "sanity_control_not_paper_experiment", **evaluate(test.withColumn("prediction", F.lit(mean)))})
            for experiment in protocol["experiments"]:
                run_id = f"{split}_{experiment['id']}"
                directory = output / run_id
                directory.mkdir()
                begin = time.perf_counter()
                log("fit_started", run_id=run_id, model=experiment["model"])
                pipeline = build_pipeline(protocol, experiment)
                features = feature_columns(protocol, experiment)
                fit_start = time.perf_counter()
                model = pipeline.fit(train)
                fit_seconds = time.perf_counter() - fit_start
                # Verify learned min/max against training data, never full data.
                scaler = model.stages[1]
                extrema = train.agg(*[fn(c).alias(f"{prefix}_{i}") for i, c in enumerate(features) for prefix, fn in (("min", F.min), ("max", F.max))]).first().asDict()
                expected_min = [float(extrema[f"min_{i}"]) for i in range(len(features))]
                expected_max = [float(extrema[f"max_{i}"]) for i in range(len(features))]
                if list(scaler.originalMin) != expected_min or list(scaler.originalMax) != expected_max:
                    raise ValueError("Scaler did not match training-only extrema")
                write_json(directory / "preprocessing.json", {"features_in_order": features, "training_min": expected_min, "training_max": expected_max, "constant_training_features": [c for c, lo, hi in zip(features, expected_min, expected_max) if lo == hi], "scaler_training_only_verified": True, "target_scaled": False})
                prediction_start = time.perf_counter()
                predictions = model.transform(test).select("source_row", "timestamp", "hour", "co_gt", "split_random", "split_chronological", "prediction").persist(StorageLevel.MEMORY_AND_DISK)
                if predictions.count() != test_n:
                    raise ValueError("Prediction count mismatch")
                prediction_seconds = time.perf_counter() - prediction_start
                metrics = evaluate(predictions)
                rows = [r.asDict() for r in predictions.orderBy("source_row").collect()]
                save_rows(directory / "predictions.csv", rows)
                model.write().save(str(directory / "pipeline_model"))
                params = effective_parameters(model.stages[-1])
                write_json(directory / "pipeline_parameters.json", [{"class": type(stage).__name__, "params": effective_parameters(stage)} for stage in model.stages])
                result = {"run_id": run_id, "experiment_id": experiment["id"], "model": experiment["model"], "feature_variant": "with_hour" if experiment["hour"] else "no_hour", "feature_count": len(features), "features": features, "training_rows": train_n, "testing_rows": test_n, "split_policy": split, "hyperparameters": params, "requested_hyperparameters": protocol["model_parameters_planned"][experiment["model"]], "seed": protocol["seed"], "estimator_seed": params.get("seed"), "experiment_classification": "PROVISIONAL_paper_baseline" if split == "random" else "chronological_diagnostic_not_paper_comparison", **metrics, "fit_seconds": fit_seconds, "prediction_seconds": prediction_seconds, "runtime_seconds": time.perf_counter() - begin, "predictions_sha256": sha(directory / "predictions.csv")}
                results.append(result)
                write_json(directory / "result.json", result)
                write_json(output / "results.json", results)
                save_rows(output / "results.csv", results)
                predictions.unpersist()
                log("fit_completed", run_id=run_id, r2=metrics["r2"], rmse=metrics["rmse"], runtime_seconds=result["runtime_seconds"])
            train.unpersist()
            test.unpersist()
        frame.unpersist()
        save_rows(output / "mean_baseline.csv", controls)
        write_json(output / "mean_baseline.json", controls)
        comparison = make_comparison(results, protocol)
        save_rows(output / "paper_comparison.csv", comparison)
        write_json(output / "paper_comparison.json", comparison)
        write_json(output / "completion.json", {"status": "success", "model_runs": len(results), "constant_controls": len(controls), "elapsed_seconds": time.perf_counter() - started, "stage2_preservation": verify_stage2(), "optimization_performed": False, "exact_paper_reproduction": False})
        log("run_completed", model_runs=len(results), output=str(output))
    except Exception:
        (output / "failure.txt").write_text(traceback.format_exc())
        log("run_failed", completed_models=len(results))
        raise
    finally:
        if spark is not None:
            spark.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-name", required=True, help="New output directory name; existing runs are never overwritten")
    parser.add_argument("--splits", nargs="+", choices=["random", "chronological"], default=["random", "chronological"])
    args = parser.parse_args()
    if len(set(args.splits)) != len(args.splits):
        parser.error("Duplicate split policies are not allowed")
    run(args)
