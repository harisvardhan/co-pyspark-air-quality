# PROVISIONAL baseline experiment specification — v1.0

This is a frozen, reproducible proposal for review. It is **not** a recovered KNIME
configuration. The machine-readable specification is `config/baseline_protocol.json`.
No estimator, imputer or scaler is fitted in Stage 2.

## Verified paper methodology

The publisher PDF, sections 3.1–3.4, identifies CO(GT) as target, removes -200 from
unspecified critical attributes, converts decimal commas, normalizes predictors
while excluding the target, extracts Hour, and uses a shared 80:20 split.
Section 3.4 lists six experiments. Section 5.1 reports the following metrics;
these are **paper values**, not project measurements.

| ID | Model | Hour | R² | MAE | RMSE | MAPE |
|---|---|---|---:|---:|---:|---:|
| E1 | Linear Regression | No | 0.888 | 0.326 | 0.495 | 26.3% |
| E2 | Linear Regression | Yes | 0.889 | 0.326 | 0.484 | 24.6% |
| E3 | Decision Tree | No | -1.87 | 2.07 | 2.47 | 94.8% |
| E4 | Random Forest | No | -1.56 | 1.97 | 2.36 | 90.2% |
| E5 | Random Forest | Yes | -1.66 | 1.99 | 2.37 | 90.1% |
| E6 | Gradient Boosted Trees | Yes | 0.921 | 0.254 | 0.407 | 19.3% |

The paper gives no exact sample count after filtering, complete feature list,
seed, partition mechanism, scaler type/range, training-only scaler fitting
guarantee, learner parameters, software versions or cross-validation procedure.
Its equation includes T, RH, AH, PT08.S1(CO), NOx(GT) and Hour, but that does not
establish a complete predictor specification for all experiments.

## PROVISIONAL target and predictors

Target: `CO(GT)` → `co_gt`, mg/m³, at the **same timestamp** as predictors.
The 11 baseline predictors, in vector order, are:

1. PT08.S1(CO) → `pt08_s1_co`
2. C6H6(GT) → `c6h6_gt`
3. PT08.S2(NMHC) → `pt08_s2_nmhc`
4. NOx(GT) → `nox_gt`
5. PT08.S3(NOx) → `pt08_s3_nox`
6. NO2(GT) → `no2_gt`
7. PT08.S4(NO2) → `pt08_s4_no2`
8. PT08.S5(O3) → `pt08_s5_o3`
9. T → `temperature`
10. RH → `relative_humidity`
11. AH → `absolute_humidity`

Append `hour` only for E2, E5 and E6. Its representation is integer 0–23, not cyclic
encoding. Choosing all non-sparse numeric predictors makes the baseline explicit
and includes the equation's covariates; it is not evidence that the authors used
this full set. The raw date/time columns are not numeric model inputs.
Exclude NMHC(GT), which is missing in 8,443/9,357 observations (90.23%). This
exclusion is a project assumption, not a stated paper rule.

The separate eight-variable sensor/weather cohort removes C6H6(GT), NOx(GT) and
NO2(GT) from that list. Same-time low-cost sensor and weather measurements are
more operationally plausible than reference-analyzer covariates. They still
depend on availability at prediction time. These datasets have different sample
sizes: isolate the effect of feature removal on a common row intersection in a
later ablation, rather than attributing all score changes to features.

## PROVISIONAL cleaning and deterministic partitions

Parse the CSV using `sep=';'`, `decimal=','`; retain its bytes unchanged. Remove
fully empty export rows/columns. Convert numeric -200 to null. Fail on malformed
numeric values, invalid timestamps or duplicate timestamps. Do not invent a row
to match UCI metadata. Retain source record ordinals for auditability.

Delete missing targets; then delete rows missing any selected predictor. This
scope is PROVISIONAL because “critical attributes” is undefined. No imputation,
interpolation, winsorization, outlier clipping or statistical feature selection is
performed. All six experiments use the same 6,941 baseline records. The 733
predictor exclusions occur after the 1,683 missing-target exclusions and should
not be double-counted. The alternative sensor/weather cohort has 7,344 records.

Both policies use `floor(4*N/5)` training rows. Seed 42 and exact membership are
stored. For the random policy, rank SHA-256 of UTF-8 `42|YYYY-MM-DDTHH:MM:SS`
ascending; assign the first training-count rows to train, tie-breaking by
`source_row`. This is a seeded pseudorandom ranking, not KNIME, sklearn or Spark's
random-split algorithm. It provides fixed membership independent of input order
and library RNG changes. The paper does not establish random splitting, so call
this a **PROVISIONAL paper-style approximation**.

For the chronological policy, sort timestamps and assign the earliest 80% to
train. This measures later-period same-time estimation. No embargo is used in
this proposal because there are no lagged/rolling windows; serial dependence
still exists and should be considered during later validation. The two policies
are separate experiments, not simultaneous masks to intersect. The row labels
`split_random` and `split_chronological` are consumed directly by Spark.

## PROVISIONAL preprocessing and metrics for Stage 3

Fit Spark MinMaxScaler, range [0, 1], on **training predictors only**, including
Hour where used. Apply the fitted transform to test. Leave the target unscaled.
MinMaxScaler is our choice because the paper's normalizer is unspecified. Tree
models do not generally require it; retaining one specified transform supports
the baseline comparison. Record constant training features and permit test
values outside the training range; do not silently clip them.

Report R², RMSE and MAE in original target units, plus compatibility MAPE:
`100 * mean(abs((y - prediction) / y))` over nonzero targets, with the excluded-zero
count. This acquired baseline has no zero targets. Preserve negative predictions
for this baseline; do not silently clip them. Report R² as undefined for a
constant evaluation target. Do not select features, parameters or preprocessing
using the held-out test set.

The JSON contains explicit **PROVISIONAL** untuned parameter choices for all four
Spark estimators, including seeds, tree depth, tree count, boosting iterations,
learning rate and linear regularization. These are not paper-reported settings.
Stage 3 must record the complete effective Spark parameter map and software
versions before fitting. Changes to statistical choices require a new version.

## Leakage and task interpretation

Using `co_gt`, a copy of it, or target-derived same-row statistics as predictors
would leak the target. Identifiers and split flags must be excluded explicitly.
PT08.S1(CO) is a sensor response, not CO(GT); using it for contemporaneous sensor
calibration is legitimate. Same-hour reference pollutants are covariates, but
their operational availability must be justified. Same-time inputs become
look-ahead information if the task is relabeled as predicting a future CO value.

No future label is constructed here. For real forecasting, specify a horizon,
align labels by timestamp, use only features available at the forecast origin,
and split/validate with appropriate temporal gaps. Retained-row adjacency is not
hour adjacency after deletion. Random splitting may share pollution episodes and
drift regimes across partitions; it cannot establish future-period robustness.

Fit scaling and any later imputation within training folds, never the full data.
Chronological scores and random-split scores must be shown separately. A score
above the paper's reported 0.921 under changed features/rows/splits is not, by
itself, proof of an improvement.
