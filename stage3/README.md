# Stage 3 — PySpark baselines

The six supported paper variants are implemented and executed on both frozen
split policies. These are **PROVISIONAL paper approximations**, not exact KNIME
reproductions. Stage 4 optimization has not begun. The original Stage 2 README
and reports remain historical, unchanged records.

Start with [the executed results report](runs/baseline_v1/report.md),
[machine-readable results](runs/baseline_v1/results.csv), and
[paper comparison](runs/baseline_v1/paper_comparison.csv).
Read [methodology.md](methodology.md) for predictor evidence and assumptions.

## Environment and rerun

Validated here: Debian 13, Python 3.12.14, OpenJDK 21.0.13, PySpark/Spark 4.0.1,
Py4J 0.10.9.9. This is the inspected cloud runtime, not your laptop. Java and system
Python were not changed. A project-local `.venv-stage3` contains the dependencies.

From `CO_PySpark_Project/`, to recreate the environment on a compatible machine:

```bash
python3.12 -m venv .venv-stage3
.venv-stage3/bin/python -m pip install -r stage3/requirements-lock.txt
```

On Windows use `.venv-stage3\Scripts\python.exe` instead of
`.venv-stage3/bin/python`. Set `JAVA_HOME` to an installed Java 17 or 21 JDK if
Java is not on PATH. Spark 4.0.1 supports Java 17/21 and Python 3.9+; this project's
NumPy pin requires Python 3.11+, and Python 3.12 is the tested choice.

Run all six variants under both policies with a **new** run name:

```bash
.venv-stage3/bin/python -m stage3.train --run-name baseline_rerun_01
.venv-stage3/bin/python -m stage3.report --run-name baseline_rerun_01
STAGE3_TEST_RUN=baseline_rerun_01 .venv-stage3/bin/python -m unittest discover -s stage3/tests -v
.venv-stage3/bin/python -m unittest discover -s tests -v
```

`STAGE3_TEST_RUN` is an environment variable; in PowerShell use
`$env:STAGE3_TEST_RUN="baseline_rerun_01"` before running the test command.
Existing run directories are never overwritten. The default tests validate
`baseline_v1`. They include one same-seed RF refit as a reproducibility check,
not a tuning experiment. Run training and integration tests sequentially to avoid
multiple concurrent Spark JVMs on a 12 GB laptop.

For a deliberately partial run, `--splits random` or `--splits chronological`
is supported. The complete acceptance tests expect both policies and all 12
model results. Use the default full run for this project's acceptance criteria.

The code checks the original Stage 2 file hashes before and after training. Do
not rerun Stage 2's audit into the original directory on a changed environment,
edit its frozen files, or call its packaging function during Stage 3: those can
replace the historical manifest/checksum file. Use a separate project copy for
any revised Stage 2 protocol. The original Stage 2 ZIP is also retained.

## Memory and deterministic execution

The session uses `local[2]`, a 2 GiB driver heap, 256 MiB driver result limit,
four shuffle partitions and two input partitions. Small DataFrames are cached
and released. Model fits run sequentially. No large grid or cross-validation is
started. Total process memory includes native/JVM/Python overhead beyond the
heap. The virtual environment occupies approximately 635 MiB of disk here and
is excluded from the deliverable ZIP.

Keep `PYSPARK_SUBMIT_ARGS` unset or explicitly compatible with the recorded 2g
heap. The script supplies `--driver-memory 2g pyspark-shell` before JVM startup
when that variable is unset. It also records the effective maximum JVM heap.
Source timestamps use `TIMESTAMP_NTZ`; the UTC session display setting does not
assign a real timezone to the source measurements.

Frozen train/test membership is loaded, never recreated with `randomSplit`.
Hash repartitioning by source_row and sorting within two partitions fixes the
execution layout without changing membership. Seed 42 is explicit for the tree
estimators; LR has no stochastic seed parameter. Complete effective parameter
maps are saved. Small floating-point or implementation differences across
hardware/Spark versions remain possible; use the pinned environment and the
provided tolerance-based tests rather than promising cross-platform bit identity.

## Files

| File or directory | Purpose |
|---|---|
| `train.py` | PySpark validation, pipelines, training, metrics and serialization |
| `config.json` | Versioned runtime configuration, frozen protocol hash |
| `requirements-lock.txt` | Exact installed Python dependency versions |
| `stage2_preservation.json` | Hashes of all 39 original Stage 2 files |
| `runs/baseline_v1/results.csv` and `.json` | Twelve model runs, features, parameters, seed, metrics, timing and classification |
| `runs/baseline_v1/paper_comparison.csv` and `.json` | Random-split contextual comparison, with explicit missing-paper statuses |
| `runs/baseline_v1/mean_baseline.*` | Separate training-mean sanity controls |
| `runs/baseline_v1/environment.json` | Actual Python/Java/Spark versions, settings and maximum JVM heap |
| `runs/baseline_v1/data_validation.json` | Schema, row counts, timestamp bounds and membership hashes |
| `runs/baseline_v1/run_config.json` | Protocol, runtime config and input/source hashes |
| `runs/baseline_v1/<policy>_<ID>/` | Predictions, fitted PipelineModel, learned scaler ranges, effective parameters and result |
| `runs/baseline_v1/events.jsonl` | Start/completion events per experiment |
| `tests/test_stage3.py` | Unit, result-artifact and Spark integration tests |
| `verification_summary.json` | Recorded test and Stage 2 preservation outcomes |
| `installation.log`, `execution_baseline_v1.log`, `test_*.log` | Actual installation, training and validation logs |
| `report.py` | Rebuild a report from completed run artifacts |
| `package_project.py` | Create a new ZIP without modifying Stage 2 checksums |

All metrics use the original CO scale. R² is dimensionless; MAE/RMSE use mg/m³;
MSE uses (mg/m³)². MAPE is included for paper compatibility and excludes zero
targets with an explicit count. No target is zero in these test partitions.
Predictions are not clipped, including negative LR predictions.

Stop at Stage 3. Review these results before choosing any Stage 4 changes.
