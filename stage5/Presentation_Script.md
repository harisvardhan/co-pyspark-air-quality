# Presentation script

Suggested delivery: 10–12 minutes plus questions. Aim for 35–50 seconds per content slide; keep the title and question slides brief. The same text is embedded in each slide’s speaker notes. Replace identity placeholders before submission.

## Slide 1: Project overview

Introduce the project as a reproducible evaluation and controlled optimization study. The prediction target is same-time reference carbon monoxide, not a future concentration. The main result is that GBT improved relative to its own frozen baselines, while validation-selected ridge regression worsened on the test sets. State that all metrics come from preserved experimental artifacts and that no models were retrained during final verification.

## Slide 2: Research paper and reproducibility gap

Identify Ashraf and Moradiya’s 2025 KNIME study and the verified best reported result, GBT with Hour at R² 0.921. The study motivates six model variants, but does not disclose its complete feature matrix, retained row count, partition mechanism or learner settings. Explain that our project is a transparent approximation, not an exact recreation of the original KNIME state.

## Slide 3: Official dataset: raw export versus usable observations

Describe the original UCI source, not a modified Kaggle copy. The raw CSV shape includes empty export artifacts. There are 9,357 actual hourly observations, and the proposed complete-case cohort has 6,941. Explain that CO(GT) is a reference-analyzer concentration in milligrams per cubic metre, while PT08.S1(CO) is a separate sensor response. The one-row discrepancy with UCI metadata remains documented.

## Slide 4: Preprocessing and feature contract

Explain semicolon parsing, decimal commas and the minus-200 missing-value sentinel. Rows missing the target or selected predictors are deleted under a provisional complete-case rule. NMHC is excluded because about 90 percent is missing. The eleven predictors are chemical sensor responses, reference pollutants and weather; Hour is added only to three variants. MinMax scaling is fitted on training data and never on the full dataset.

## Slide 5: PySpark architecture on a 12 GB laptop

Trace the Python driver through Py4J into Spark’s JVM execution. DataFrames and ML pipelines are the central abstractions. The verified setup uses Spark 4.0.1, Python 3.12 and Java 21, with local two-thread execution and a two-gibibyte JVM heap. Stress that local[2] is one machine, not two cluster nodes. This demonstrates distributed-compatible programming concepts but supplies no empirical cluster scalability result.

## Slide 6: Four model families, six supported experiments

Briefly distinguish the models: linear regression fits a global additive relation; a tree partitions feature space; random forest averages randomized trees; boosting adds trees sequentially to reduce the current loss. The paper supports six variants because Hour is added to LR, RF and GBT. There is no GBT-without-Hour result here, so we cannot isolate an Hour effect for boosting.

## Slide 7: Experimental design: freeze, validate, then test

Explain that all outer splits have 5,552 training and 1,389 test rows and are read from disk rather than redrawn. Random-split tuning uses 4,441 inner-training and 1,111 validation rows. Chronological tuning uses two expanding windows, with validation strictly after training. All four choices were locked before any Stage 4 test evaluation. Nevertheless, Stage 3 test results had already been seen, so this is not a completely blind evaluation.

## Slide 8: Baseline results: LR + Hour leads both policies

Read the main observed baseline ranking: LR with Hour has the highest R² in both policies. The random score is 0.922116 and the chronological score is 0.886866. The comparison is descriptive and uses different test rows for the two policies. The paper’s negative tree and forest scores were not reproduced; missing original settings prevent diagnosing why. Do not describe the numerical LR score as beating the paper.

## Slide 9: Controlled tuning: a bounded, predeclared search

Explain the small search budget: eight GBT configurations, six linear configurations and unchanged controls. The search changes only hyperparameters; features, cleaning, outer memberships and preprocessing policy remain fixed. Candidate selection minimizes pooled validation RMSE within each family and policy. There are 42 validation fits and four final fits. This is not an enormous grid, and it does not tune against the outer test scores.

## Slide 10: Optimization outcomes: GBT gains, ridge worsens

Emphasize the matched comparison with each model’s own Stage 3 baseline. Random GBT RMSE decreases by 6.25 percent and chronological GBT by 2.38 percent. The selected ridge model increases test RMSE by 3.32 and 1.43 percent, respectively. Those negative outcomes are retained; no test-driven replacement was made. Neither the gains nor the regressions are claimed statistically significant.

## Slide 11: Paper comparison: contextual, not a controlled contest

Present only verified reported metrics. The paper’s GBT R² is 0.921 with RMSE 0.407. Our tuned random GBT has R² 0.919356 and RMSE 0.400524. Different target variances can produce a lower RMSE but a lower R² across studies. Because exact rows, predictors, filtering and settings are unknown, there is no direct superiority claim. Chronological diagnostics are not compared against the paper’s unknown partition.

## Slide 12: Random versus chronological: different diagnostics

Distinguish a randomly mixed same-time estimation task from estimation in a later period. Chronological GBT improves against its own baseline, but remains below the corresponding random R². This is consistent with a harder or shifted evaluation distribution, but does not prove sensor drift caused the difference. Both protocols still use same-time inputs: chronological splitting alone does not turn the task into future forecasting.

## Slide 13: Limitations and scientific interpretation

List the main limits plainly. Complete-case selection can change the population. Same-time reference NOx, NO2 and benzene require operational availability. The original paper’s settings remain provisional. Tests have been inspected before, and one seed with few validation windows does not establish significance. Finally, local[2] demonstrates a programming architecture rather than cluster speedup or fault tolerance. These limitations constrain the scope of every conclusion.

## Slide 14: Conclusion and defensible future work

Summarize the contribution as an evidence chain: official source, deterministic preparation, frozen splits, training-only pipelines, bounded validation and preserved results. GBT has observed matched gains, while ridge does not generalize its validation advantage to these test sets. Future work could obtain the KNIME workflow, test sensor-only inputs on a common cohort, reserve new temporal test data and benchmark actual multiple-node execution. Those future steps were not performed here.

## Slide 15: Questions

Invite questions on split integrity, leakage, Spark architecture and the negative ridge result. Be ready to explain that PT08.S1(CO) differs from CO(GT), that a training-mean baseline is not the test mean used in R², and that validation success need not transfer to test data. Direct detailed reference questions to the report bibliography and reproducibility questions to the demonstration guide.
