# Stage 3 handoff — implementation deferred

Stage 2 is ready for review. Stage 3 has not begun. No model or scaler has been
fitted; Spark is not installed in the inspected runtime.

## Proposed execution contract after review

1. Install the optional Spark requirements in an isolated environment, validate
   Python/Java/Spark compatibility, and create one resource-limited session.
2. Read `data/prepared/baseline_rows.csv` with an explicit schema: source_row
   integer, timestamp as source wall-clock `timestamp_ntz`, hour integer,
   target/predictors double, split_key and split labels string. Parse timestamps
   using `yyyy-MM-dd HH:mm:ss`; source timezone is unknown. Do not reinterpret
   dates as UTC instants. Assert `hour(timestamp)` equals the stored Hour.
3. Verify the manifest, source hashes, 6,941-row cohort and 5,552/1,389 partition
   counts. Load the feature whitelist and experiment list from the protocol.
4. Implement E1 Linear Regression first. Fit the scaler and estimator using only
   the random-policy training rows, transform test, and retain predictions keyed
   by source_row/timestamp. Never feed audit IDs/split flags into VectorAssembler.
5. Log a training-mean constant baseline for context, then R²/RMSE/MAE/MAPE,
   split membership hashes, complete parameter maps, versions and run metadata.
   The train-mean baseline is not the test-mean denominator used in R².
6. Run E2 through E6 on exactly the same partition and cohort. Persist each run
   separately from the paper's reported values. Do not aim to recreate the paper's
   anomalously poor tree scores by selecting bad configurations.
7. Keep chronological robustness results separately labeled. Reserve tuning,
   additional GBT Hour ablations, sensor-only comparisons and true forecasting
   for the subsequent approved experiment plan. Do not tune on the final test set.

## Readiness and open issues

- Official sources, immutable data checks, complete audit, schema mapping,
  deterministic membership, tests and a proposed versioned protocol are present.
- Exact paper replication is blocked by missing KNIME settings, not by data access.
- Review the PROVISIONAL predictor list, deletion scope, scaler and split method.
- Confirm the laptop OS/available Python and Java before giving OS-specific setup
  commands; the cloud inspection is not evidence about the laptop's installation.
- The pinned Spark version is a compatible proposal; installation and a Spark
  startup/schema smoke test belong to Stage 3.

Stop after Stage 2. No performance-improvement claim is justified at this point.
