"""Fixed-budget hyperparameter search, selection lock, then final evaluation."""
import argparse
import copy
import hashlib
import json
import math
import re
import time
import traceback
from datetime import datetime, timezone
from pathlib import Path

from pyspark.sql import functions as F
from stage3 import train as base

ROOT = base.ROOT
STAGE = ROOT / "stage4"
METRICS = ("r2", "rmse", "mae", "mse")


def verify_prior():
    snapshot = json.loads((STAGE / "prior_preservation.json").read_text())
    for name, digest in snapshot.items():
        if base.sha(ROOT / name) != digest:
            raise ValueError(f"Prior artifact changed: {name}")
    return {"verified_unchanged_files": len(snapshot)}


def get_config():
    cfg = json.loads((STAGE / "config.json").read_text())
    assert cfg["stage3_config_sha256"] == base.sha(ROOT / "stage3/config.json")
    assert cfg["stage2_protocol_sha256"] == base.sha(ROOT / "config/baseline_protocol.json")
    assert cfg["features"] == base.read_protocol()["features"] + ["hour"]
    return cfg


def validation_memberships(rows, policy, seed=1042):
    """Use only IDs/timestamps and frozen training labels; no outcome information."""
    eligible = [r for r in rows if r[f"split_{policy}"] == "train"]
    n = len(eligible)
    if n != 5552:
        raise ValueError("Expected frozen 5,552-row training set")
    if policy == "random":
        eligible.sort(key=lambda r: (hashlib.sha256(f"{seed}|{r['source_row']}".encode()).hexdigest(), r["source_row"]))
        specifications = [(0, n * 4 // 5, n * 4 // 5, n)]
    elif policy == "chronological":
        eligible.sort(key=lambda r: (r["timestamp"], r["source_row"]))
        specifications = [(0, n * 3 // 5, n * 3 // 5, n * 4 // 5), (0, n * 4 // 5, n * 4 // 5, n)]
    else:
        raise ValueError("Unknown policy")
    result = []
    for fold, (a, b, c, d) in enumerate(specifications, 1):
        for role, subset in (("train", eligible[a:b]), ("validation", eligible[c:d])):
            for row in subset:
                result.append({"policy": policy, "fold": fold, "role": role, "source_row": row["source_row"], "timestamp": str(row["timestamp"])})
    return result


def choose_candidate(rows):
    """Pure function: selection input contains validation scores only."""
    if not rows or any(not math.isfinite(r["validation_rmse"]) for r in rows):
        raise ValueError("No finite validation result")
    minimum = min(r["validation_rmse"] for r in rows)
    return min((r for r in rows if abs(r["validation_rmse"] - minimum) <= 1e-12), key=lambda r: r["tie_order"])


def make_pipeline(candidate):
    protocol = copy.deepcopy(base.read_protocol())
    protocol["model_parameters_planned"][candidate["model"]] = candidate["parameters"]
    return base.build_pipeline(protocol, {"model": candidate["model"], "hour": True})


def check_scaler(model, training, features):
    bounds = training.agg(*[fn(c).alias(f"{tag}_{i}") for i, c in enumerate(features) for tag, fn in (("lo", F.min), ("hi", F.max))]).first()
    lo, hi = [float(bounds[f"lo_{i}"]) for i in range(len(features))], [float(bounds[f"hi_{i}"]) for i in range(len(features))]
    if lo != list(model.stages[1].originalMin) or hi != list(model.stages[1].originalMax):
        raise ValueError("Scaler not fitted exclusively on the intended training partition")
    return {"features": features, "training_min": lo, "training_max": hi, "train_only_verified": True}


def deltas(baseline, new):
    result = {}
    for metric in METRICS:
        result[f"delta_{metric}"] = new[metric] - baseline[metric]
        result[f"pct_change_{metric}"] = 100 * (new[metric] - baseline[metric]) / abs(baseline[metric]) if baseline[metric] else None
    return result


def run(run_name):
    if not re.fullmatch(r"[a-zA-Z0-9_-]+", run_name):
        raise ValueError("Invalid run name")
    verify_prior()
    cfg = get_config()
    out = STAGE / "runs" / run_name
    out.mkdir(parents=True, exist_ok=False)
    base.write_json(out / "frozen_config.json", cfg)
    (out / "optimize_source.py").write_bytes(Path(__file__).read_bytes())
    started = time.perf_counter()
    spark = None

    def log(event, **values):
        row = {"event": event, "utc": datetime.now(timezone.utc).isoformat(), **values}
        with (out / "events.jsonl").open("a") as f:
            f.write(json.dumps(row, allow_nan=False) + "\n")
        print(json.dumps(row, allow_nan=False), flush=True)

    try:
        spark = base.start_spark()
        base.write_json(out / "environment.json", base.record_environment(spark, base.config()))
        frame = base.load_data(spark, base.read_protocol()).cache()
        base.write_json(out / "outer_data_validation.json", base.validate_data(frame, base.read_protocol()))
        keys = [r.asDict() for r in frame.select("source_row", "timestamp", "split_random", "split_chronological").collect()]
        all_memberships = [m for policy in ("random", "chronological") for m in validation_memberships(keys, policy, cfg["validation_seed"])]
        base.save_rows(out / "validation_memberships.csv", all_memberships)
        log("protocol_frozen", config_sha256=base.sha(out / "frozen_config.json"), memberships_sha256=base.sha(out / "validation_memberships.csv"))
        candidate_results, fold_results, selections = [], [], []
        for policy in ("random", "chronological"):
            membership = spark.createDataFrame([m for m in all_memberships if m["policy"] == policy])
            folds = []
            for fold in sorted({m["fold"] for m in all_memberships if m["policy"] == policy}):
                parts = {}
                for role in ("train", "validation"):
                    ids = membership.filter((F.col("fold") == fold) & (F.col("role") == role)).select("source_row")
                    # Explicit membership join; preserve the fixed two-partition execution layout.
                    parts[role] = frame.join(ids, "source_row", "left_semi").repartition(2, "source_row").sortWithinPartitions("source_row").cache()
                    parts[role].count()
                if policy == "chronological":
                    if parts["train"].agg(F.max("timestamp")).first()[0] >= parts["validation"].agg(F.min("timestamp")).first()[0]:
                        raise ValueError("Forward validation violated")
                folds.append((fold, parts))
            for candidate in cfg["candidates"]:
                directory = out / f"validation_{policy}_{candidate['candidate_id']}"
                directory.mkdir()
                candidate_start = time.perf_counter()
                combined = []
                log("candidate_started", policy=policy, candidate=candidate["candidate_id"])
                for fold, parts in folds:
                    fit_start = time.perf_counter()
                    model = make_pipeline(candidate).fit(parts["train"])
                    fit_seconds = time.perf_counter() - fit_start
                    base.write_json(directory / f"fold_{fold}_preprocessing.json", check_scaler(model, parts["train"], cfg["features"]))
                    base.write_json(directory / f"fold_{fold}_parameters.json", base.effective_parameters(model.stages[-1]))
                    pred = model.transform(parts["validation"]).select("source_row", "timestamp", "co_gt", "prediction").withColumn("fold", F.lit(fold)).cache()
                    metrics = base.evaluate(pred)
                    records = [r.asDict() for r in pred.orderBy("source_row").collect()]
                    combined.extend(records)
                    fold_results.append({"policy": policy, "candidate_id": candidate["candidate_id"], "model": candidate["model"], "fold": fold, "training_rows": parts["train"].count(), "validation_rows": len(records), "parameters": candidate["parameters"], "seed": cfg["seed"], "fit_seconds": fit_seconds, "runtime_seconds": time.perf_counter() - fit_start, **metrics})
                    pred.unpersist()
                # The chronological validation windows are disjoint. Pool their
                # held-out predictions; do not average fold R² values.
                pooled = spark.createDataFrame(combined).cache()
                metrics = base.evaluate(pooled)
                pooled.unpersist()
                base.save_rows(directory / "predictions.csv", sorted(combined, key=lambda x: (x["fold"], x["source_row"])))
                result = {"policy": policy, **candidate, "seed": cfg["seed"], "validation_rows": len(combined), "validation_folds": len(folds), **{f"validation_{k}": v for k, v in metrics.items()}, "runtime_seconds": time.perf_counter() - candidate_start}
                candidate_results.append(result)
                base.write_json(out / "candidate_results.json", candidate_results)
                base.save_rows(out / "candidate_results.csv", candidate_results)
                base.save_rows(out / "fold_results.csv", fold_results)
                log("candidate_completed", policy=policy, candidate=candidate["candidate_id"], validation_rmse=metrics["rmse"], runtime_seconds=result["runtime_seconds"])
            for model_name in ("GBTRegressor", "LinearRegression"):
                eligible = [r for r in candidate_results if r["policy"] == policy and r["model"] == model_name]
                selected = choose_candidate(eligible)
                selections.append({**selected, "search_seconds": sum(r["runtime_seconds"] for r in eligible)})
            for _, parts in folds:
                for df in parts.values():
                    df.unpersist()
        # Crucially lock all four choices before ANY Stage 4 test evaluation.
        base.write_json(out / "selection_lock.json", {"selected_at_utc": datetime.now(timezone.utc).isoformat(), "config_sha256": base.sha(out / "frozen_config.json"), "candidate_results_sha256": base.sha(out / "candidate_results.json"), "selected": selections, "test_metrics_used_for_selection": False})
        log("all_selections_locked", choices=[f"{r['policy']}:{r['candidate_id']}" for r in selections])
        stage3 = json.loads((ROOT / "stage3/runs/baseline_v1/results.json").read_text())
        final = []
        for selected in selections:
            policy, family = selected["policy"], selected["model"]
            name = f"final_{policy}_{selected['candidate_id']}"
            directory = out / name
            directory.mkdir()
            training = frame.filter(F.col(f"split_{policy}") == "train")
            test = frame.filter(F.col(f"split_{policy}") == "test")
            log("final_fit_started", policy=policy, candidate=selected["candidate_id"])
            final_start = time.perf_counter()
            model = make_pipeline(selected).fit(training)
            fit_seconds = time.perf_counter() - final_start
            base.write_json(directory / "preprocessing.json", check_scaler(model, training, cfg["features"]))
            pred = model.transform(test).select("source_row", "timestamp", "co_gt", "split_random", "split_chronological", "prediction").cache()
            metrics = base.evaluate(pred)
            if metrics["prediction_rows"] != 1389:
                raise ValueError("Incomplete final predictions")
            base.save_rows(directory / "predictions.csv", [r.asDict() for r in pred.orderBy("source_row").collect()])
            pred.unpersist()
            model.write().save(str(directory / "pipeline_model"))
            base.write_json(directory / "effective_parameters.json", base.effective_parameters(model.stages[-1]))
            old = next(r for r in stage3 if r["split_policy"] == policy and r["model"] == family and r["feature_variant"] == "with_hour")
            delta = deltas(old, metrics)
            result = {"policy": policy, "model": family, "candidate_id": selected["candidate_id"], "baseline_experiment": old["experiment_id"], "parameters": selected["parameters"], "features": cfg["features"], "training_rows": 5552, "testing_rows": 1389, "validation_rows": selected["validation_rows"], "seed": cfg["seed"], **{f"validation_{k}": selected[f"validation_{k}"] for k in METRICS}, **{f"baseline_{k}": old[k] for k in METRICS}, **metrics, **delta, "test_minus_validation_rmse": metrics["rmse"] - selected["validation_rmse"], "test_minus_validation_r2": metrics["r2"] - selected["validation_r2"], "search_seconds": selected["search_seconds"], "final_fit_seconds": fit_seconds, "final_runtime_seconds": time.perf_counter() - final_start, "descriptive_rmse_reduction_at_least_1pct": delta["pct_change_rmse"] <= -1.0, "statistical_significance": "NOT ASSESSED", "test_previously_inspected": True}
            final.append(result)
            base.write_json(out / "final_results.json", final)
            base.save_rows(out / "final_results.csv", final)
            log("final_evaluated", policy=policy, candidate=selected["candidate_id"], r2=metrics["r2"], rmse=metrics["rmse"], delta_rmse=delta["delta_rmse"])
        frame.unpersist()
        base.write_json(out / "completion.json", {"status": "success", "candidates_evaluated": len(candidate_results), "validation_fits": len(fold_results), "selected_final_fits": len(final), "total_seconds": time.perf_counter() - started, "preservation": verify_prior(), "test_used_for_selection": False})
        log("completed", total_seconds=time.perf_counter() - started)
    except Exception:
        (out / "failure.txt").write_text(traceback.format_exc())
        raise
    finally:
        if spark:
            spark.stop()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-name", required=True)
    run(parser.parse_args().run_name)
