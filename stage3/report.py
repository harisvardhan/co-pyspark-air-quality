"""Build an evidence-based report from an existing completed Stage 3 run."""
import argparse
import json
from pathlib import Path

from stage3.train import ROOT, read_protocol, save_rows, verify_stage2


def build_report(run_name):
    directory = ROOT / "stage3/runs" / run_name
    results = json.loads((directory / "results.json").read_text())
    completion = json.loads((directory / "completion.json").read_text())
    if completion["status"] != "success":
        raise ValueError("Cannot summarize an incomplete run as successful")
    protocol = read_protocol()
    random = [r for r in results if r["split_policy"] == "random"]
    chrono = [r for r in results if r["split_policy"] == "chronological"]
    best = {split: max(rows, key=lambda r: r["r2"]) for split, rows in (("random", random), ("chronological", chrono)) if rows}
    lines = ["# Stage 3 — executed untuned PySpark baselines", "", "These are PROVISIONAL paper approximations. No hyperparameter search or optimization was performed. All original Stage 2 files remain unchanged.", "", "## Observed random-split results", "", "All models use the frozen 5,552 training / 1,389 test rows. A feature count of 12 means the 11 baseline predictors plus Hour.", "", "| Experiment | Model | Features | R² | RMSE | MAE | MSE | MAPE % | Runtime s |", "|---|---|---:|---:|---:|---:|---:|---:|---:|"]
    for row in random:
        lines.append(f"| {row['experiment_id']} | {row['model']} ({row['feature_variant']}) | {row['feature_count']} | {row['r2']:.6f} | {row['rmse']:.6f} | {row['mae']:.6f} | {row['mse']:.6f} | {row['mape_pct']:.3f} | {row['runtime_seconds']:.2f} |")
    if random:
        r = best["random"]
        lines += ["", f"The highest observed random-test R² is {r['r2']:.6f}, from {r['model']} ({r['feature_variant']}). This is the ranking under the frozen project configuration, not a tuned winner or evidence of superiority over the paper."]
    lines += ["", "## Separate chronological diagnostic", "", "The first 5,552 retained observations train each model; the last 1,389 test it. Training ends 2005-01-30 14:00 and testing starts 2005-01-30 15:00. This is later-period contemporaneous estimation, not future forecasting. These scores are not paired with the paper's scores.", "", "| Experiment | Model | R² | RMSE | MAE | MSE | MAPE % |", "|---|---|---:|---:|---:|---:|---:|"]
    for row in chrono:
        lines.append(f"| {row['experiment_id']} | {row['model']} ({row['feature_variant']}) | {row['r2']:.6f} | {row['rmse']:.6f} | {row['mae']:.6f} | {row['mse']:.6f} | {row['mape_pct']:.3f} |")
    if chrono:
        r = best["chronological"]
        lines += ["", f"The highest chronological R² is {r['r2']:.6f}, from {r['model']} ({r['feature_variant']}). The lower diagnostic scores show sensitivity to this held-out time period. They do not isolate a single cause such as sensor drift."]
    lines += ["", "## Paper comparison — contextual only", "", "The publisher PDF (§5.1) and supplied research report verify R², MAE, RMSE and MAPE. The machine-readable comparison includes all four and marks paper MSE NOT REPORTED, without deriving or inventing a reported MSE. The table below highlights R² and RMSE.", "", "| Experiment | Paper R² | Our random R² | Paper RMSE | Our random RMSE |", "|---|---:|---:|---:|---:|"]
    for row in random:
        p = next(e["paper"] for e in protocol["experiments"] if e["id"] == row["experiment_id"])
        lines.append(f"| {row['experiment_id']} | {p['r2']:.3f} | {row['r2']:.6f} | {p['rmse']:.3f} | {row['rmse']:.6f} |")
    lines += ["", "None of these is a controlled, exact replication comparison. Random-split runs are the closest available paper-style approximation, but the paper's split mechanism itself is unknown. The exact predictors, deletion scope, retained rows, normalization, hyperparameters and KNIME versions remain unresolved. The paper's best reported model is GBT + Hour (R² 0.921); this project's untuned ranking differs. The extremely negative paper DT/RF scores were not reproduced, and no parameters were changed to force that behavior.", "", "## Supported Hour comparisons", "", "Only the paper's LR and RF pairs permit a within-family Hour comparison here. Both members of each pair use identical rows, split membership and family settings. GBT without Hour and DT with Hour were not run.", "", "| Policy | Family | R² without Hour | R² with Hour | Difference (with − without) |", "|---|---|---:|---:|---:|"]
    for policy in ("random", "chronological"):
        for family, a, b in (("LR", "E1", "E2"), ("RF", "E4", "E5")):
            pair = {r["experiment_id"]: r for r in results if r["split_policy"] == policy}
            if a in pair and b in pair:
                lines.append(f"| {policy} | {family} | {pair[a]['r2']:.6f} | {pair[b]['r2']:.6f} | {pair[b]['r2'] - pair[a]['r2']:.6f} |")
    lines += ["", "These are descriptive effects under one fixed seed and partition, without significance testing or generalization claims. No additional feature ablation was introduced.", "", "## Validation and runtime", "", f"The main run completed {completion['model_runs']} model fits and {completion['constant_controls']} training-mean controls in {completion['elapsed_seconds']:.2f} seconds on this cloud runtime. Per-model runtime includes evaluation and serialization, and is not a distributed scaling benchmark. JVM startup and initial data validation are excluded from per-model timing. The JVM heap was confirmed at 2 GiB; total process memory includes Python and native overhead.", "", "Each model saved 1,389 predictions with original IDs, timestamps, targets and both split labels. Spark aggregate metric formulas were checked against RegressionEvaluator. Training-only scaler extrema were verified for every fit. Automated tests additionally check artifact integrity, independent metric recomputation, inference without the target, model reloads, test outliers, invalid data, membership tampering and fixed-seed RF reproducibility. Test outputs are retained in stage3/test_stage3.log and stage3/test_stage2_regression.log; verification_summary.json records their actual completion status.", "", "The execution logs contain nonfatal native-Hadoop fallback, plan-display truncation and unregularized-LR warnings. The test log also contains PySpark socket ResourceWarnings during collection. No model fit failed, no system package was changed, and no parameter was adjusted to improve a score. The Spark session was stopped after the run and after the integration tests.", "", "## Scientific limits and next review", "", "The input is a complete-case subset with 11 PROVISIONAL same-time predictors. Same-hour CO-targeted sensor response is distinct from the reference CO label. Reference NOx, NO2 and benzene inputs assume those measurements are available at inference time; they are not appropriate future-time inputs for a claimed forecast. The target, identifiers and split flags never enter the feature vector. All preprocessing fits use training data only.", "", "No imputers, clipping, parameter optimization, extra GBT ablations, sensor-only modeling or future-label experiments were performed. No result here establishes a performance improvement over the paper. Review the baseline choices and unresolved paper settings before Stage 4.", ""]
    destination = directory / "report.md"
    body = "\n".join(lines)
    if destination.exists() and destination.read_text() != body:
        raise FileExistsError("An existing report differs; keep it and choose a new run name/version")
    destination.write_text(body)
    verify_stage2()
    print(destination)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-name", default="baseline_v1")
    build_report(parser.parse_args().run_name)
