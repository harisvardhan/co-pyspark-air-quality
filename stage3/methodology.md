# Stage 3 methodology and paper evidence

The available Stage 2 README, manifest, audit/data dictionary, specification,
mapping, tests, user research report and publisher PDF were inspected before
implementation. `paper_text.txt` is a text extraction of the preserved PDF;
its sections 3.1–3.4 and 5.1 establish the methodology and reported metric table.
The original PDF has the same checksum as the user-uploaded copy. The report's
historical citation tokens are not treated as newly retrieved evidence.

## Evidence versus PROVISIONAL choices

| Item | Verified paper statement | This implementation |
|---|---|---|
| Target | CO(GT), §3.1 | `co_gt`, original mg/m³ |
| Missingness | Remove -200 from critical attributes, including CO | Frozen Stage 2 complete cases across target and all 11 chosen predictors; scope PROVISIONAL |
| Predictors | Named variables/families and one equation; no full matrix | Frozen 11-predictor list; exact list PROVISIONAL |
| Hour | Extracted from Date/Time; present in LR + Hour, RF + Hour, GBT + Hour | Same three variants, numeric 0–23 |
| Normalization | Predictor normalization, target excluded | Training-only MinMaxScaler [0,1]; transform type/range PROVISIONAL |
| Split | Shared 80:20, mechanism and seed absent | Frozen Stage 2 random labels; separate frozen chronological diagnostic |
| Hyperparameters | Not disclosed | Unchanged explicit Stage 2 provisional settings, never tuned |
| Metrics | R², MAE, RMSE, MAPE | All four plus user-requested MSE; paper MSE NOT REPORTED |
| Software | KNIME, version/nodes unspecified | Python 3.12.14, PySpark 4.0.1 and Java 21.0.13 |

## Exact feature order and evidence

“Confirmed” below means the variable is explicitly named in the paper, not that
its use is proven for every model. **Every complete model predictor list remains
PROVISIONAL.** The target is excluded from all input vectors.

| Order | CSV variable → prepared name | Evidence of use in paper |
|---:|---|---|
| 1 | PT08.S1(CO) → pt08_s1_co | Explicit in printed equation (§5); confirmed named predictor |
| 2 | C6H6(GT) → c6h6_gt | Exact model use not stated; inferred inclusion |
| 3 | PT08.S2(NMHC) → pt08_s2_nmhc | PT08 family named; individual use inferred |
| 4 | NOx(GT) → nox_gt | Explicit in equation (§5); confirmed named predictor |
| 5 | PT08.S3(NOx) → pt08_s3_nox | PT08 family named; individual use inferred |
| 6 | NO2(GT) → no2_gt | Named in dataset description (§3.1); predictor use inferred |
| 7 | PT08.S4(NO2) → pt08_s4_no2 | PT08 family named; individual use inferred |
| 8 | PT08.S5(O3) → pt08_s5_o3 | PT08 family named; individual use inferred |
| 9 | T → temperature | Explicit predictor in §4.1 and equation |
| 10 | RH → relative_humidity | Explicit predictor in §4.1 and equation |
| 11 | AH → absolute_humidity | Explicit predictor in §4.1 and equation |
| 12, when enabled | Hour → hour | Explicit in §3.3 and the three named Hour variants |

NMHC(GT) is excluded as in Stage 2 due to extreme missingness; this is not a
verified paper exclusion. The alternative sensor/weather cohort is preserved
but not modeled in Stage 3. No target-based feature selection occurs.

## Pipeline and fixed model settings

Each fit is a Spark `Pipeline` with `VectorAssembler(handleInvalid="error")`,
`MinMaxScaler(min=0,max=1)` and one regressor. The entire pipeline is fitted on
the selected training rows. The fitted scaler's extrema are checked against
those rows. The test set is transformed only, and no fit uses the complete data.
Each saved PipelineModel supports inference without the CO label column.

- **LR:** maxIter=100, regParam=0, elasticNetParam=0, fitIntercept=true,
  standardization=false, tol=1e-6, solver=auto, loss=squaredError.
- **DT:** maxDepth=5, maxBins=32, minInstancesPerNode=1, minInfoGain=0,
  impurity=variance, seed=42.
- **RF:** numTrees=20, maxDepth=5, maxBins=32, minInstancesPerNode=1,
  minInfoGain=0, impurity=variance, subsamplingRate=1,
  featureSubsetStrategy=onethird, bootstrap=true, seed=42.
- **GBT:** maxIter=20, maxDepth=5, maxBins=32, minInstancesPerNode=1,
  minInfoGain=0, stepSize=0.1, subsamplingRate=1,
  featureSubsetStrategy=all, lossType=squared, seed=42.

These are the frozen project's **PROVISIONAL defaults**, not reported KNIME
parameters. All remaining effective Spark defaults are recorded in each model's
`pipeline_parameters.json` and the results JSON. UID differences between
otherwise identical Spark objects are not hyperparameter changes. No tuning,
cross-validation or test-set-driven parameter adjustment occurs.

## Splits, metrics and leakage

All six variants use exactly the same 6,941 records, including the Hour variants.
Each policy retains exactly 5,552 training and 1,389 test IDs. Loaded membership
hashes must match Stage 2; equal counts alone are insufficient. Random and
chronological experiments use separate fits/scalers. The random policy is the
closest contextual paper comparison, but its equivalence to the paper's unknown
partition is unverified. Chronological results do not appear in the paper table.

Metrics are computed as R² = 1 − SSE/SST, MSE = mean(squared error), RMSE = sqrt(MSE),
MAE = mean(absolute error). Spark RegressionEvaluator independently checks these.
R² is null for a constant target. MAPE = 100 × mean(abs(error/target)) on nonzero
targets, with the zero exclusion count recorded. Tests recompute metrics from
saved predictions with Python arithmetic. Labels and predictions are checked
for missing/nonfinite values; predictions remain on the original scale and are
not clipped. The training-mean predictor is a separate sanity control, not one
of the paper's six models.

CO(GT), its aliases, row IDs, timestamps and split metadata are barred from the
assembler; only the exact frozen whitelist is accepted. PT08.S1(CO) is a distinct
sensor response and can legitimately estimate same-time reference CO. However,
reference NOx, NO2 and benzene would need to be available operationally at that
timestamp. Using those future-time measurements to forecast future CO would
introduce look-ahead information. No horizon/shift is defined here: this is
contemporaneous CO estimation, not a forecast. Learned normalization never uses
the test set. Random mixing of temporally related observations remains a limit
of the paper-style approximation.

## Limits on interpretation

The paper's R²/MAE/RMSE/MAPE are verified reported numbers, not independently
certified experimental outputs. Missing paper settings prevent controlled exact
reproduction. A different best model or a numerically higher score in this
project does not establish performance improvement. One fixed seed and two fixed
holdouts do not quantify variability or statistical significance. Native execution
time on this small dataset is not a claim of cluster speedup.

The Stage 3 report describes the observed results. Stage 4 decisions remain for
review; no optimization work is included.
