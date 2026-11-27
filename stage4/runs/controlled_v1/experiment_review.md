# Stage 4 experiment review — controlled optimization

This is the Stage 4 review record, not the final academic report or presentation. Candidate choices were locked using training-only validation before Stage 4 test evaluation. Stage 3 test scores had already been seen; this evaluation is not completely blind.

## Matched outcomes

Each entry compares the same family and split policy with its own Stage 3 baseline, using identical data, 12 predictors, preprocessing policy and 5,552/1,389 outer membership. Validation is an inner random holdout or pooled predictions from two forward chronological windows.

| Policy / model | Selected | Stage 3 test R² / RMSE | Validation R² / RMSE | Stage 4 test R² / RMSE | ΔR² | ΔRMSE | RMSE change % | Search + final s |
|---|---|---|---|---|---:|---:|---:|---:|
| random / GBT + Hour | G2 | 0.908249 / 0.427217 | 0.913273 / 0.438121 | 0.919356 / 0.400524 | +0.011107 | -0.026693 | -6.25% | 149.50 |
| random / LR + Hour | L2 | 0.922116 / 0.393610 | 0.889864 / 0.493720 | 0.916863 / 0.406668 | -0.005253 | +0.013058 | +3.32% | 16.88 |
| chronological / GBT + Hour | G7 | 0.835339 / 0.530764 | 0.836890 / 0.686460 | 0.843091 / 0.518120 | +0.007752 | -0.012645 | -2.38% | 232.07 |
| chronological / LR + Hour | L2 | 0.886866 / 0.439949 | 0.877224 / 0.595569 | 0.883619 / 0.446219 | -0.003248 | +0.006270 | +1.43% | 19.42 |

Changes are Stage 4 minus Stage 3: negative RMSE change is favorable. Percentage change uses the absolute baseline metric as denominator. RMSE/MAE are in mg/m³; MSE is in (mg/m³)². R² is dimensionless.

## Selected parameters and all requested metrics

| Policy / candidate | Hyperparameters | Validation MAE / MSE | Test MAE / MSE | Test − validation RMSE | Final fit / full final runtime s |
|---|---|---|---|---:|---|
| random / G2 | depth=5, rounds=60, rate=0.1, bins=32, leaf_min=1 | 0.279725 / 0.191950 | 0.253323 / 0.160419 | -0.037597 | 18.35 / 21.76 |
| random / L2 | regParam=0.001, elasticNet=0.0 | 0.297922 / 0.243760 | 0.267759 / 0.165379 | -0.087053 | 0.77 / 2.36 |
| chronological / G7 | depth=5, rounds=60, rate=0.05, bins=64, leaf_min=5 | 0.446703 / 0.471227 | 0.349845 / 0.268448 | -0.168340 | 18.86 / 20.71 |
| chronological / L2 | regParam=0.001, elasticNet=0.0 | 0.380969 / 0.354702 | 0.302348 / 0.199111 | -0.149350 | 0.63 / 2.22 |

All other hyperparameters remain the frozen Stage 3 choices. GBT seed is 42; LR has no stochastic seed. The inner random holdout uses hashing salt 1042. Full effective parameters, all candidate scores and fold predictions are saved.

## Interpretation

- **random GBT + Hour:** The observed RMSE reduction exceeds the predeclared 1% descriptive threshold. RMSE changed by -6.25%. No post-test configuration replacement was made.
- **random LR + Hour:** Test RMSE is worse than its Stage 3 baseline; validation selection did not transfer to this test set. RMSE changed by +3.32%. No post-test configuration replacement was made.
- **chronological GBT + Hour:** The observed RMSE reduction exceeds the predeclared 1% descriptive threshold. RMSE changed by -2.38%. No post-test configuration replacement was made.
- **chronological LR + Hour:** Test RMSE is worse than its Stage 3 baseline; validation selection did not transfer to this test set. RMSE changed by +1.43%. No post-test configuration replacement was made.

The 1% criterion is a transparent descriptive rule, not a domain-validated minimum important difference. Statistical significance and population-level reliability are **not assessed**. Validation-to-test gaps also reflect refitting on more rows and different time periods/target distributions; they are not pure overfitting estimates. A validation winner may legitimately do worse on the fixed test set.

The complete optimization run took 438.50 seconds, with 42 validation fits and 4 final fits. Per-family search sums exclude shared Spark startup/data validation. Fits ran sequentially using local[2] and the same 2 GiB JVM heap. Effective settings and software versions are in environment.json.

## Scientific limits and provenance

This remains contemporaneous CO estimation. PT08.S1(CO) is a separate sensor response, not the CO(GT) reference target. Other PT08 sensors and weather inputs require same-time availability. NOx(GT), NO2(GT) and C6H6(GT) require reference-analyzer measurements and restrict real-world deployment. Hour is a timestamp feature. The target and all direct target transformations are excluded. The exact feature list is still a provisional paper approximation.

Stage 3 test results were previously inspected. Small validation samples, one seed, temporal dependence, complete-case selection, possible drift and repeated test exposure limit conclusions. No uncertainty analysis was used to justify significance. The paper’s best reported R²≈0.921 is not a matched benchmark: its predictors, filtering, normalization, split and learner settings are uncertain. These observations do not establish that the paper has been beaten.

All earlier project artifacts are hash-checked for preservation. The selection lock precedes every final evaluation in events.jsonl. Learned scalers are independently checked against inner-training ranges and full outer-training ranges as appropriate. Automated tests independently recalculate metrics, verify exact memberships, reject leakage, audit ordering and load saved models. See stage4/verification_summary.json for executed test outcomes.

Stop after Stage 4 for review. No final academic report or presentation has been started.
