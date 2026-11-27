# Reproducible local demonstration

The default demo verifies artifacts and loads a saved model for five predictions.
It **does not train, tune, redraw a split or change an earlier result**. Complete
environment setup before the presentation; installing Spark is not part of the
seven-minute live demo.

## Setup on a laptop

Extract the project ZIP and open a terminal in `CO_PySpark_Project/`. The tested
combination is Python 3.12, Java 21 and PySpark 4.0.1. Java 17 is also supported by
Spark 4.0.1. The project dependency pins require Python 3.11 or newer; use 3.12 for
the documented configuration. These are recommendations, not an inspection of
your laptop. The ZIP intentionally excludes the large virtual environment.

Linux/macOS:

```bash
python3.12 --version
java -version
python3.12 -m venv .venv-stage3
.venv-stage3/bin/python -m pip install -r stage3/requirements-lock.txt
.venv-stage3/bin/python stage5/verify_evidence.py
.venv-stage3/bin/python -m stage5.demo --model random_G2
```

Windows PowerShell:

```powershell
py -3.12 --version
java -version
py -3.12 -m venv .venv-stage3
.\.venv-stage3\Scripts\python.exe -m pip install -r stage3\requirements-lock.txt
.\.venv-stage3\Scripts\python.exe stage5\verify_evidence.py
.\.venv-stage3\Scripts\python.exe -m stage5.demo --model random_G2
```

If Java is installed but unavailable on PATH, configure `JAVA_HOME` and PATH to
that JDK using the operating system's environment settings. Keep the existing
system Python/Java; the language packages belong in the project environment.
Spark uses `local[2]` and a 2 GiB JVM heap before startup, with four shuffle
partitions. Run one Spark session at a time on the 12 GB laptop.

`verify_evidence.py` uses only the Python standard library: it recalculates saved
metrics, checks memberships, parameters, scaler ranges and preservation hashes.
`demo.py` loads a stored PipelineModel and confirms its five outputs agree with
saved predictions. The target column is removed before inference. Current
wall-clock time and live pollution data are not involved.

## Seven-minute demonstration plan

| Time | Action | Explain |
|---|---|---|
| 0:00–0:45 | Show report title and source paper DOI | Same-time CO estimation; approximate paper reproduction. |
| 0:45–1:45 | Run `stage5/verify_evidence.py` | Recomputed metrics and unchanged historical artifacts; no fitting. |
| 1:45–2:30 | Open `reports/audit_summary.md` and baseline CSV header | 9,471 raw rows versus 9,357 observations; 6,941 complete cases. |
| 2:30–3:30 | Show `config/baseline_protocol.json` and `stage4/runs/controlled_v1/selection_lock.json` | Exact predictors; fixed 5,552/1,389 outer split; validation selection precedes tests. |
| 3:30–4:45 | Run `python -m stage5.demo --model random_G2` using the venv | VectorAssembler → saved scaler → saved GBT; no label column needed at inference. |
| 4:45–5:45 | Show `stage5/figures/matched_test_rmse.png` | GBT test RMSE falls 6.25% randomly and 2.38% chronologically. |
| 5:45–6:20 | Show ridge rows in `stage4/runs/controlled_v1/final_results.csv` | Validation success did not transfer; report worse test errors honestly. |
| 6:20–7:00 | State limitations and invite questions | Previously seen tests, provisional paper settings, no forecasting/scalability claim. |

If a local Spark startup problem occurs, show the delivered demo log and saved
predictions as **recorded evidence**, explicitly stating that the live inference
did not run. Do not imply that displaying a CSV is executing a model.

## Exact optional experiment reruns

These commands **fit models**. They are supplied for later reproduction and were
not executed during Stage 5. Use fresh run names; original directories are
protected against replacement.

```bash
.venv-stage3/bin/python -m stage3.train --run-name submission_baseline_01
.venv-stage3/bin/python -m stage3.report --run-name submission_baseline_01
.venv-stage3/bin/python -m stage4.optimize --run-name submission_optimization_01
```

The Stage 4 script deliberately compares with the original frozen Stage 3
baseline, not automatically with a newly named run. That is part of its matched
protocol. Revising the baseline requires a separately versioned project.

For complete historical acceptance tests (the Stage 3 suite includes an RF refit):

```bash
.venv-stage3/bin/python -m unittest discover -s tests -v
.venv-stage3/bin/python -m unittest discover -s stage3/tests -v
.venv-stage3/bin/python -m unittest discover -s stage4/tests -v
```

Do not call these all “read-only tests”: the Stage 3 RF reproducibility check fits
a model, although it does not overwrite historical model files. Stage 5 instead
uses its independent verification and saved-model inference demonstration.

## Why use PySpark on one laptop?

The academic purpose is to learn schema-controlled DataFrames, lazy plans and
actions, partitions, caching, JVM execution, estimators versus transformers,
training-only pipelines and model persistence. These abstractions can be moved
to a larger deployment. This dataset does not require a cluster, and no speedup
over pandas or scikit-learn has been established. `local[2]` means two local task
threads, not two machines. An actual scalability claim would require multi-node
experiments, suitable workloads and controlled measurements.
