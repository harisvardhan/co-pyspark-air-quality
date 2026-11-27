# Viva preparation — concise, evidence-based answers

1. **What is the precise prediction task?** Estimate same-time reference CO(GT)
   in mg/m³ from contemporaneous sensors, pollutants, weather and optional Hour.
   No future target or forecast horizon is constructed.

2. **Which paper did you select?** Ashraf and Moradiya's 2025 article, DOI
   10.67065/f1nggh35, on CO prediction using UCI Air Quality and KNIME.

3. **Is this an exact replication?** No. The paper does not disclose its complete
   features, cleaned rows, split mechanism, scaler or learner settings. Our
   approximation documents those choices as provisional.

4. **Why do the dataset counts differ?** The raw CSV has 9,471 rows and 17
   columns, including 114 empty rows and two empty columns. It contains 9,357
   meaningful records; UCI's 9,358 metadata discrepancy remains unresolved.

5. **What does −200 represent?** UCI documents it as a missing/invalid-reading
   sentinel. It is converted to null, not treated as a physical concentration.

6. **Why exclude NMHC(GT)?** It is missing in 8,443 of 9,357 records, about 90.23%.
   Its exclusion is a provisional project choice, not a verified paper rule.

7. **How many model observations remain?** 6,941 complete cases under the fixed
   target/predictor definition, with 5,552 training and 1,389 test rows per policy.

8. **Why not impute missing values?** The paper describes filtering without an
   imputation method. Complete-case deletion makes the approximation explicit,
   although it can introduce selection bias.

9. **Is PT08.S1(CO) the target?** No. It is a CO-sensitive sensor response.
   CO(GT) is the certified reference-analyzer concentration used as the label.

10. **Is a CO-sensitive sensor inherently leakage?** Not for same-time sensor
    calibration if the signal is available. It would be look-ahead information
    if taken from the future timestamp of a claimed forecast.

11. **What operational issue arises with NOx(GT), NO2(GT) and C6H6(GT)?** They
    assume reference-analyzer measurements are available at estimation time,
    which can limit low-cost deployment without those instruments.

12. **How is the outer random split reproducible?** It uses saved labels from
    SHA-256 ranking of seed 42 and timestamp. Spark does not draw another split.

13. **What does the chronological split measure?** Later-period same-time
    estimation. It does not become forecasting merely because training precedes
    test in time.

14. **Why fit the scaler only on training data?** Learning ranges from test data
    uses information from the evaluation population. Each validation fold fits
    its own scaler; final refits use only the outer-training set.

15. **What does the pipeline contain?** VectorAssembler, fitted MinMaxScaler
    and a regressor. CO(GT), row IDs, timestamps and split flags are not features.

16. **Why scale tree inputs if trees generally do not need scaling?** The paper
    describes normalized predictors. We retain one explicit train-only
    preprocessing policy, while acknowledging that monotonic scaling usually
    preserves split ordering.

17. **What does R² mean?** One minus SSE divided by SST around the evaluation
    mean. It is dimensionless and can be negative; constant targets make it
    undefined under the reported policy.

18. **How do RMSE, MAE and MSE differ?** MAE averages absolute errors. MSE averages
    squared errors and weights large errors more strongly. RMSE is its square
    root, restoring the target's units.

19. **What are the metric units?** R² has none; RMSE and MAE use mg/m³; MSE uses
    (mg/m³)². MAPE is a percentage and can be unstable for small targets.

20. **Is the training-mean control the same as the R² reference mean?** No. The
    control predicts the mean of training targets. The R² denominator uses the
    evaluation-set mean.

21. **Which Stage 3 model performed best?** LR + Hour had the highest observed
    R² under both policies: 0.922116 random and 0.886866 chronological.

22. **What did Hour demonstrate?** Small descriptive gains for the LR and RF
    pairs under the recorded configuration. No GBT-without-Hour run exists, so
    GBT's Hour contribution cannot be isolated.

23. **How do RF and GBT differ?** RF averages randomized trees to reduce variance.
    GBT fits an additive sequence of trees following the current loss gradient.

24. **How large was the optimization search?** Eight GBT and six LR settings,
    including unchanged controls. One random holdout plus two chronological
    folds produce 42 validation fits, followed by four selected final refits.

25. **How were winners selected?** Minimum pooled training-only validation RMSE
    within each family/policy, with a deterministic tie rule. All four choices
    were locked before Stage 4 final-test evaluation.

26. **What prevents future-to-past training in chronological validation?** Each
    fold uses an expanding training prefix and a strictly later validation
    window, all inside the frozen chronological outer-training set.

27. **What improved after tuning?** GBT test RMSE fell 6.25% randomly and 2.38%
    chronologically relative to its own Stage 3 baselines. These are observed
    matched changes, not significance claims.

28. **Why might more GBT rounds help?** They can reduce remaining approximation
    error through additional residual fitting. That is a plausible mechanism;
    the experiment did not measure a formal bias–variance decomposition.

29. **Why did ridge worsen?** Its small penalty won validation but lost on the
    fixed test sets. Shrinkage bias, sampling variation and distribution change
    are hypotheses, not proven causes. Validation improvement is not guaranteed
    to transfer.

30. **Did you replace ridge after seeing worse test scores?** No. The selected
    configuration and negative outcomes remain recorded to avoid test-driven
    reselection.

31. **Have you beaten the paper?** That is not established. Its exact evaluation
    state is unknown, so a numerically larger R² is not a controlled comparison.

32. **Why can a lower RMSE coexist with a lower R² across studies?** The studies
    can have different target variance in their evaluation sets; R² normalizes
    squared error by that variance.

33. **Are the final tests completely blind?** No. Stage 3 scores were already
    inspected. Stage 4 selection used training-only validation, but prior
    exposure still limits the interpretation of later test comparisons.

34. **Are the gains statistically significant?** No significance analysis or
    uncertainty interval was performed. The 1% descriptive threshold is not a
    hypothesis test or domain-validated minimum important difference.

35. **Why use Spark for a small dataset?** To demonstrate portable DataFrame/ML
    architecture, explicit schemas, partitions, pipelines and persistence.
    The project does not claim the dataset needs Spark or that Spark is faster.

36. **What does local[2] mean?** Spark runs locally using two task threads. It is
    one machine, not a two-node cluster. Network and scaling behavior remain
    untested.

37. **What is lazy evaluation?** DataFrame transformations construct a plan;
    actions such as count, collect or model fitting trigger execution. Caching
    can reuse computed partitions when materialized.

38. **Estimator versus transformer?** An estimator learns parameters through
    fit and returns a model/transformer. A transformer applies a defined mapping
    using transform. A fitted scaler must not be refitted at inference time.

39. **How are files protected?** Prior artifacts are hash-checked; training run
    directories reject replacement; original archives and predictions are
    preserved. SHA-256 detects changes but is not a publisher signature.

40. **What would be your next defensible experiment?** Reserve untouched future
    data, test a sensor-only feature set on common rows, obtain the original
    KNIME workflow, or benchmark an actual multi-node Spark deployment. None of
    those proposed extensions has been claimed as completed.
