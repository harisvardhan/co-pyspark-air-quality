# Stage 4 protocol and scientific limits

## Scope and preservation

The saved Stage 3 results match the user's rounded summary, including the
chronological winner and recorded 31 passing tests. CSV and JSON metrics agree.
The Stage 2 audit/preparation code, manifest, baseline protocol, paper mapping,
Stage 3 pipeline code, fitted parameters, logs, methods, research report and
publisher PDF were examined. The paper's six experiments and its GBT + Hour
R² of 0.921 are verified reported facts. Its full experimental state is unknown.

Primary comparisons use the exact Stage 3 6,941-row complete-case cohort and
the same 5,552/1,389 outer splits. The two optimized models both use the same
12-variable feature list and train-only MinMaxScaler as their own baselines.
No data cleaning, feature engineering, imputation, target scaling, clipping or
prediction-horizon changes are introduced. Regularization effects are thus
separated from feature-engineering effects; no feature-engineering arm was
needed for this controlled search.

## Predictor validity

The ordered predictors remain PT08.S1(CO), C6H6(GT), PT08.S2(NMHC), NOx(GT),
PT08.S3(NOx), NO2(GT), PT08.S4(NO2), PT08.S5(O3), T, RH, AH and Hour.

| Predictor group | Scientific role and availability |
|---|---|
| PT08.S1(CO) | CO-sensitive sensor signal, distinct from the certified CO(GT) label. Legitimate for same-time calibration if the signal is available. |
| Other four PT08 sensors | Cross-sensitive chemical sensor signals; measurements must exist at the estimation timestamp. They are not direct CO(GT) transformations. |
| NOx(GT), NO2(GT), C6H6(GT) | Contemporaneous reference-analyzer pollutants; availability depends on a co-located analyzer. This limits deployment without such instruments. Their exact use in every paper model is unverified. |
| T, RH, AH | Same-time meteorological measurements; availability assumed and humidity inputs may be correlated. |
| Hour | Known from the source wall-clock timestamp, integer 0–23. Timezone remains unspecified. No learned transformation is applied. |
| CO(GT) | Label only, never a predictor or source of engineered features. |
| Row IDs, timestamps, split flags | Audit/partition metadata only; never passed to VectorAssembler. |

There is no future-shifted target. This remains **contemporaneous CO estimation**,
not future forecasting. Same-time reference/sensor measurements from a future
prediction timestamp would be look-ahead information in a forecasting task.
The pipeline uses a strict feature whitelist, not an inferred “all numeric columns”
rule. Direct label copies/transforms are not created. Stage 2's sparse-NMHC
exclusion and complete-case selection remain provisional paper assumptions.

## Candidate budget and justification

GBT candidates inherit seed=42, loss=squared, featureSubsetStrategy=all and
subsamplingRate=1, with other fixed settings inherited from Stage 3.

| ID | maxDepth | maxIter | stepSize | maxBins | minInstancesPerNode | Rationale |
|---|---:|---:|---:|---:|---:|---|
| G0 | 5 | 20 | 0.10 | 32 | 1 | Unchanged Stage 3 control |
| G1 | 3 | 20 | 0.10 | 32 | 1 | Less tree complexity |
| G2 | 5 | 60 | 0.10 | 32 | 1 | More boosting rounds |
| G3 | 5 | 60 | 0.05 | 32 | 1 | Shrinkage with more rounds |
| G4 | 5 | 20 | 0.10 | 64 | 1 | Finer split resolution |
| G5 | 5 | 20 | 0.10 | 32 | 10 | Larger leaves |
| G6 | 3 | 60 | 0.10 | 64 | 5 | Bounded combined shallow-tree setting |
| G7 | 5 | 60 | 0.05 | 64 | 5 | Bounded combined shrinkage setting |

LR candidates retain maxIter=100, tol=1e-6, solver=auto, fitIntercept=true,
standardization=false and squaredError loss. MinMax preprocessing remains part
of each training pipeline. On this scaled representation:

| ID | regParam | elasticNetParam | Rationale |
|---|---:|---:|---|
| L0 | 0 | 0 | Unchanged Stage 3 control |
| L1 | 0.0001 | 0 | Weak ridge penalty |
| L2 | 0.001 | 0 | Small ridge penalty |
| L3 | 0.01 | 0 | Moderate ridge penalty |
| L4 | 0.1 | 0 | Stronger ridge penalty |
| L5 | 0.001 | 0.5 | Mixed L1/L2 penalty |

LR has no stochastic seed parameter. Seed 42 is retained for GBT and outer
provenance; the independent inner-holdout ranking salt is 1042. All candidates,
including the original settings, are evaluated. Combined GBT configurations
cannot isolate the effect of each changed parameter; they remain attributable
to hyperparameter changes as a group rather than feature changes.

## Validation, selection and final evaluation

The random inner holdout is determined by hashing IDs within the frozen random
training set; it does not use targets. The chronological outer training set is
timestamp-ordered, with expanding training prefixes and subsequent validation
windows. Earlier validation observations may enter the later training prefix,
which is valid forward validation. No future observations train a model that
predicts past observations. No embargo is used because no lags/windows are
constructed; serial dependence remains a limitation.

Preprocessing fits separately inside every fold. Each candidate's validation
predictions are saved and independently auditable. For chronology, pooled
validation RMSE across the two nonoverlapping windows is the primary selection
criterion. All families and policies finish selection before final testing.
There is no early stopping driven by outer test performance and no test-driven
retry or winner replacement. Selected models are refitted on all outer training
rows; fold validation and final test metrics therefore also differ in training
sample size as well as evaluation period/population.

Final metrics are R², RMSE, MAE and MSE, with additional MAPE for continuity.
Absolute change is Stage 4 minus the same-policy, same-family Stage 3 metric.
Percentage change is 100 × absolute change / abs(Stage 3 metric), undefined for
a zero baseline. Negative RMSE/MAE/MSE change is favorable; positive R² change is
favorable. Validation-to-test gaps are test minus validation. Chronological
results compare only with the chronological Stage 3 counterpart, not the paper.

The predeclared 1% relative RMSE reduction threshold is a **descriptive reporting
rule**, not a domain-validated minimum important difference or a significance
test. No uncertainty interval or hypothesis test is used, so no statistical
significance or general population improvement is claimed. Small changes, one
seed, limited validation windows, complete-case selection, possible sensor drift
and repeated examination of the outer test set limit interpretation. Stage 3
test scores were already seen; this is not a completely blind evaluation.

The paper lacks exact predictors, deletion scope, scaler specification, split
mechanism, learner settings and versions. Comparing this matched project change
with its own baseline is more controlled than comparison with the paper. A
score greater than 0.921 does not establish that the paper has been beaten.

Stage 4 outputs are experiment records for review, not the final academic report
or presentation. No subsequent stage is started.
