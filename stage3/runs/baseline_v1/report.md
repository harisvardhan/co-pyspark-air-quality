# Stage 3 — executed untuned PySpark baselines

These are PROVISIONAL paper approximations. No hyperparameter search or optimization was performed. All original Stage 2 files remain unchanged.

## Observed random-split results

All models use the frozen 5,552 training / 1,389 test rows. A feature count of 12 means the 11 baseline predictors plus Hour.

| Experiment | Model | Features | R² | RMSE | MAE | MSE | MAPE % | Runtime s |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| E1 | LinearRegression (no_hour) | 11 | 0.920467 | 0.397756 | 0.258812 | 0.158210 | 19.445 | 7.95 |
| E2 | LinearRegression (with_hour) | 12 | 0.922116 | 0.393610 | 0.254830 | 0.154929 | 19.324 | 5.49 |
| E3 | DecisionTreeRegressor (no_hour) | 11 | 0.883908 | 0.480556 | 0.317306 | 0.230934 | 22.074 | 6.44 |
| E4 | RandomForestRegressor (no_hour) | 11 | 0.903404 | 0.438352 | 0.286242 | 0.192152 | 21.124 | 4.99 |
| E5 | RandomForestRegressor (with_hour) | 12 | 0.903963 | 0.437082 | 0.286055 | 0.191041 | 21.190 | 4.73 |
| E6 | GBTRegressor (with_hour) | 12 | 0.908249 | 0.427217 | 0.274512 | 0.182514 | 19.506 | 9.56 |

The highest observed random-test R² is 0.922116, from LinearRegression (with_hour). This is the ranking under the frozen project configuration, not a tuned winner or evidence of superiority over the paper.

## Separate chronological diagnostic

The first 5,552 retained observations train each model; the last 1,389 test it. Training ends 2005-01-30 14:00 and testing starts 2005-01-30 15:00. This is later-period contemporaneous estimation, not future forecasting. These scores are not paired with the paper's scores.

| Experiment | Model | R² | RMSE | MAE | MSE | MAPE % |
|---|---|---:|---:|---:|---:|---:|
| E1 | LinearRegression (no_hour) | 0.883234 | 0.446956 | 0.289536 | 0.199770 | 27.459 |
| E2 | LinearRegression (with_hour) | 0.886866 | 0.439949 | 0.286913 | 0.193555 | 26.844 |
| E3 | DecisionTreeRegressor (no_hour) | 0.851092 | 0.504736 | 0.346468 | 0.254759 | 28.886 |
| E4 | RandomForestRegressor (no_hour) | 0.868843 | 0.473697 | 0.316638 | 0.224389 | 27.956 |
| E5 | RandomForestRegressor (with_hour) | 0.870794 | 0.470161 | 0.313043 | 0.221052 | 28.267 |
| E6 | GBTRegressor (with_hour) | 0.835339 | 0.530764 | 0.358099 | 0.281711 | 28.271 |

The highest chronological R² is 0.886866, from LinearRegression (with_hour). The lower diagnostic scores show sensitivity to this held-out time period. They do not isolate a single cause such as sensor drift.

## Paper comparison — contextual only

The publisher PDF (§5.1) and supplied research report verify R², MAE, RMSE and MAPE. The machine-readable comparison includes all four and marks paper MSE NOT REPORTED, without deriving or inventing a reported MSE. The table below highlights R² and RMSE.

| Experiment | Paper R² | Our random R² | Paper RMSE | Our random RMSE |
|---|---:|---:|---:|---:|
| E1 | 0.888 | 0.920467 | 0.495 | 0.397756 |
| E2 | 0.889 | 0.922116 | 0.484 | 0.393610 |
| E3 | -1.870 | 0.883908 | 2.470 | 0.480556 |
| E4 | -1.560 | 0.903404 | 2.360 | 0.438352 |
| E5 | -1.660 | 0.903963 | 2.370 | 0.437082 |
| E6 | 0.921 | 0.908249 | 0.407 | 0.427217 |

None of these is a controlled, exact replication comparison. Random-split runs are the closest available paper-style approximation, but the paper's split mechanism itself is unknown. The exact predictors, deletion scope, retained rows, normalization, hyperparameters and KNIME versions remain unresolved. The paper's best reported model is GBT + Hour (R² 0.921); this project's untuned ranking differs. The extremely negative paper DT/RF scores were not reproduced, and no parameters were changed to force that behavior.

## Supported Hour comparisons

Only the paper's LR and RF pairs permit a within-family Hour comparison here. Both members of each pair use identical rows, split membership and family settings. GBT without Hour and DT with Hour were not run.

| Policy | Family | R² without Hour | R² with Hour | Difference (with − without) |
|---|---|---:|---:|---:|
| random | LR | 0.920467 | 0.922116 | 0.001649 |
| random | RF | 0.903404 | 0.903963 | 0.000559 |
| chronological | LR | 0.883234 | 0.886866 | 0.003633 |
| chronological | RF | 0.868843 | 0.870794 | 0.001951 |

These are descriptive effects under one fixed seed and partition, without significance testing or generalization claims. No additional feature ablation was introduced.

## Validation and runtime

The main run completed 12 model fits and 2 training-mean controls in 81.48 seconds on this cloud runtime. Per-model runtime includes evaluation and serialization, and is not a distributed scaling benchmark. JVM startup and initial data validation are excluded from per-model timing. The JVM heap was confirmed at 2 GiB; total process memory includes Python and native overhead.

Each model saved 1,389 predictions with original IDs, timestamps, targets and both split labels. Spark aggregate metric formulas were checked against RegressionEvaluator. Training-only scaler extrema were verified for every fit. Automated tests additionally check artifact integrity, independent metric recomputation, inference without the target, model reloads, test outliers, invalid data, membership tampering and fixed-seed RF reproducibility. Test outputs are retained in stage3/test_stage3.log and stage3/test_stage2_regression.log; verification_summary.json records their actual completion status.

The execution logs contain nonfatal native-Hadoop fallback, plan-display truncation and unregularized-LR warnings. The test log also contains PySpark socket ResourceWarnings during collection. No model fit failed, no system package was changed, and no parameter was adjusted to improve a score. The Spark session was stopped after the run and after the integration tests.

## Scientific limits and next review

The input is a complete-case subset with 11 PROVISIONAL same-time predictors. Same-hour CO-targeted sensor response is distinct from the reference CO label. Reference NOx, NO2 and benzene inputs assume those measurements are available at inference time; they are not appropriate future-time inputs for a claimed forecast. The target, identifiers and split flags never enter the feature vector. All preprocessing fits use training data only.

No imputers, clipping, parameter optimization, extra GBT ablations, sensor-only modeling or future-label experiments were performed. No result here establishes a performance improvement over the paper. Review the baseline choices and unresolved paper settings before Stage 4.
