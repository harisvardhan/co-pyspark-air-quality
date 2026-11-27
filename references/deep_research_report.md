# Research-Paper Examination: *Machine Learning–Driven Carbon Monoxide Prediction: A Case Study Using the UCI Air Quality Dataset*

## Paper identity, authenticity, and publication record

The finalized paper is authentic and publicly accessible from the publisher’s own journal site. Its full title is *Machine Learning–Driven Carbon Monoxide Prediction: A Case Study Using the UCI Air Quality Dataset*, authored by **Manzur Ashraf** and **Kishan Moradiya**, both listed with the Sydney International School of Technology and Commerce / SISTC, Melbourne. The publisher page assigns the DOI **10.67065/f1nggh35**, records the publication date as **July 27, 2025**, places it in **Vol. 1, No. 1 (July 2025)** of *The Australian Journal of Artificial Intelligence Review*, and makes the paper available under a **CC BY 4.0** license. citeturn507129view0turn300789view1

The publisher-hosted PDF is nine pages long and matches the title, authors, abstract, methods, results, references, and appendix displayed by the journal. I examined all nine PDF pages, including the KNIME workflow and output figures in the appendix. citeturn761139view0turn118733view0turn118733view7turn118733view8

The journal states that it is indexed or discoverable in **Google Scholar, Crossref, OpenAlex, Semantic Scholar, Dimensions, and BASE**, and gives online ISSN **2982-3323**. The existence of the DOI is also corroborated by the publisher DOI link. I can therefore verify that the journal itself claims Google Scholar indexing; however, I could not independently retrieve a direct Google Scholar article record through the available browsing interface, so I would describe the paper as **publisher-verified and DOI-identified, with Google Scholar indexing claimed by the journal rather than independently confirmed here**. citeturn300789view3

A ResearchGate record also exists for the same title, authors, July 2025 date, and DOI, but the publisher PDF is the authoritative version for our project. citeturn867668search2

One important academic-quality observation is that the paper’s bibliography is very short: it contains only four entries, of which one Delhi study is cited only as a title and year without full bibliographic metadata. The other references are Sinha & Singh, the UCI dataset, and KNIME. This does not invalidate the paper, but it makes the literature review relatively thin and leaves part of the comparative context difficult to audit independently. citeturn761139view0turn118733view7

## Section-by-section examination of the paper

The **abstract and introduction** define the task as predicting or “forecasting” carbon monoxide concentration from the UCI Air Quality dataset using regression models. The models named are Linear Regression, Decision Tree, Random Forest, and Gradient Boosted Trees. The main methodological novelty claimed by the authors is the addition of an **Hour** feature extracted from timestamp information to capture diurnal pollution patterns. The abstract reports **R² = 0.921** for GBT with Hour and states that Random Forest performed poorly. citeturn761139view0turn118733view0

The introduction frames the research question approximately as follows: does a model such as Random Forest, which reportedly performs well on Delhi air-quality data, remain superior when applied to a chemically and structurally different sensor dataset from Italy? The paper also asks whether temporal feature engineering improves prediction. These questions are not formally enumerated as “RQ1/RQ2,” but they are clearly implied by the stated motivation and experimental comparison. citeturn761139view0turn118733view1

The **literature review** contrasts the study with two prior air-quality studies involving Indian or Delhi data. It says those studies reported Random Forest performance near **R² ≈ 0.90**, but criticizes them for limited preprocessing transparency, unclear validation, and lack of temporal feature engineering. The current paper therefore claims contributions in three areas: explicit data cleaning, normalization, and Hour-based temporal feature engineering, followed by comparison of several regressors on a sensor-oriented CO problem. citeturn761139view0turn118733view2

The **methodology** states that the UCI Air Quality dataset was used, with `CO(GT)` as the prediction target. The paper says the data contain **9,471 instances and 17 attributes**, collected between **March 2004 and April 2005**. It identifies pollutant variables such as `CO(GT)`, `NOx(GT)`, `NO2(GT)`, meteorological variables `T`, `RH`, `AH`, and the `PT08.*` chemical-sensor signals. citeturn761139view0turn118733view2turn118733view3

The paper explicitly says that `-200` values representing missing or invalid readings were removed from “critical attributes,” including `CO(GT)`. It also states that decimal-comma strings such as `"2,3"` were converted to decimal-point form, and that affected columns including `CO(GT)`, `T`, `RH`, and `AH` were converted to numeric types. Finally, it says that **all feature variables were normalized while the target was excluded from normalization**. citeturn761139view0turn118733view3

The paper does **not** describe any imputation method. There is no reported mean, median, interpolation, KNN, forward fill, or model-based imputation. Its wording indicates deletion/filtering of invalid records rather than imputation. The appendix workflow also shows filtering and preprocessing nodes, but the text does not give an exact row-retention rule for every variable. Therefore the precise cleaned sample size is **unknown** from the paper. citeturn761139view0turn118733view7

For feature engineering, `Date` and `Time` are merged into a DateTime value, and `Hour` is extracted. No day-of-week, month, season, lagged CO value, rolling statistic, or future-shifted label is described. citeturn761139view0turn118733view3

For training and evaluation, the paper states an **80:20 train/test split**, with the same partition used for all models. It does not state whether that partition is random or chronological, does not provide a random seed, does not report stratification or temporal blocking, and does not provide exact train/test row counts. No cross-validation is reported. Indeed, cross-validation is mentioned only as possible future work. citeturn761139view0turn118733view3turn118733view6

The six reported experiments are Linear Regression, Linear Regression + Hour, Decision Tree Regression, Random Forest Regression, Random Forest + Hour, and GBT + Hour. The paper does not report a GBT-without-Hour result or a Decision-Tree-with-Hour result. citeturn761139view0turn118733view3

Crucially, the paper gives **no explicit hyperparameters** for any learner. It does not report tree depth, number of trees, number of boosting iterations, learning rate, minimum node size, feature subsampling, Random Forest feature strategy, regularization, stopping rule, or any hyperparameter search. It also does not specify KNIME version or learner-node versions. Therefore exact algorithmic reproduction from the paper alone is impossible. Any attempt to infer KNIME defaults would be an assumption, not a verified fact. citeturn761139view0turn118733view7

The paper evaluates with **R², MAE, RMSE, and MAPE**. It does not report MSE directly. citeturn761139view0turn118733view3

### All reported model results

| Model | R² | MAE | RMSE | MAPE | Status |
|---|---:|---:|---:|---:|---|
| Linear Regression | 0.888 | 0.326 | 0.495 | 26.3% | Reported |
| Linear Regression + Hour | 0.889 | 0.326 | 0.484 | 24.6% | Reported |
| Random Forest | -1.56 | 1.97 | 2.36 | 90.2% | Reported |
| Random Forest + Hour | -1.66 | 1.99 | 2.37 | 90.1% | Reported |
| Decision Tree | -1.87 | 2.07 | 2.47 | 94.8% | Reported |
| GBT + Hour | **0.921** | **0.254** | **0.407** | **19.3%** | Reported best |

These values are reproduced directly from the paper’s results table and model sections. citeturn761139view0turn118733view4turn118733view5

The paper also prints a linear equation containing `T`, `RH`, `AH`, `PT08.S1(CO)`, `NOx(GT)`, `Hour`, and an intercept. That equation shows that at least one fitted linear model used both meteorological measurements and contemporaneous sensor/reference-pollutant values. However, the paper does not give a definitive complete predictor list for every model, so we should not infer that all six experiments used exactly those six predictors. citeturn761139view0turn118733view5

The **discussion and conclusion** attribute the GBT result to cleaning, Hour-based feature engineering, and the sequential residual-correction behavior of boosting. The paper concludes that model effectiveness is dataset-dependent and suggests future LSTM forecasting, live sensor streams, additional pollutants, cross-validation, and a dashboard. citeturn761139view0turn118733view6

The appendix contains a KNIME workflow, a GBT score figure, a predicted-versus-observed scatter plot, and a bar chart. The scatter plot visually shows predictions tracking `CO(GT)` reasonably closely, but figures alone do not establish reproducibility because the workflow settings are not documented in readable parameter form. citeturn118733view7turn118733view8

## Forensic examination of the UCI Air Quality dataset

The paper cites the **UCI Machine Learning Repository Air Quality dataset**, repository ID **360**. The primary UCI page gives dataset DOI **10.24432/C59K5F**, creator **Saverio Vito**, a regression/time-series designation, **15 features**, and **9,358 instances**. It provides two files: `AirQualityUCI.csv` and `AirQualityUCI.xlsx`. The current UCI page states a **CC BY 4.0** license. citeturn300789view2turn867668search0

UCI describes the data as hourly averages from a multisensor gas device deployed at road level in a polluted Italian urban area. It states that five metal-oxide sensor responses were recorded alongside ground-truth concentrations supplied by a co-located certified analyzer. It also warns about cross-sensitivity, concept drift, and sensor drift, and explicitly states that missing values are encoded as **-200**. citeturn300789view2

The target `CO(GT)` is described by UCI as the **true hourly averaged CO concentration from a reference analyzer**, in **mg/m³**. In other words, `CO(GT)` is not merely another low-cost sensor output; it is the reference measurement used as ground truth. `PT08.S1(CO)`, by contrast, is the response of a tin-oxide sensor nominally targeted at CO. citeturn300789view2

The full raw-variable mapping is:

| Raw column | Meaning | Unit / role |
|---|---|---|
| `Date` | Observation date | DD/MM/YYYY |
| `Time` | Observation time | HH.MM.SS |
| `CO(GT)` | Reference CO concentration | mg/m³, **target in paper** |
| `PT08.S1(CO)` | Tin-oxide sensor response nominally targeted to CO | Sensor signal |
| `NMHC(GT)` | Reference non-methane hydrocarbons | µg/m³ |
| `C6H6(GT)` | Reference benzene concentration | µg/m³ |
| `PT08.S2(NMHC)` | Titania sensor response nominally targeted to NMHC | Sensor signal |
| `NOx(GT)` | Reference NOx concentration | ppb |
| `PT08.S3(NOx)` | Tungsten-oxide sensor response nominally targeted to NOx | Sensor signal |
| `NO2(GT)` | Reference NO₂ concentration | µg/m³ |
| `PT08.S4(NO2)` | Tungsten-oxide sensor response nominally targeted to NO₂ | Sensor signal |
| `PT08.S5(O3)` | Indium-oxide sensor response nominally targeted to O₃ | Sensor signal |
| `T` | Temperature | °C |
| `RH` | Relative humidity | % |
| `AH` | Absolute humidity | UCI does not clearly expose a unit in the table |

This mapping comes from the primary UCI variable documentation. citeturn300789view2

There is an important inconsistency between the paper and the UCI metadata. UCI says **9,358 instances and 15 features** and describes the recording period as March 2004 through February 2005. The paper says **9,471 instances and 17 attributes** and March 2004 through April 2005. citeturn300789view2turn761139view0

That discrepancy is highly informative rather than merely an error. Independent inspections of the commonly distributed `AirQualityUCI.csv` show that parsing the raw semicolon-delimited file can yield **9,471 rows × 17 columns**, because the CSV contains two completely empty trailing columns (`Unnamed: 15`, `Unnamed: 16`) and **114 completely empty trailing rows**. The meaningful measurement portion contains **9,357 non-empty records** in those inspections. citeturn428695search2turn428695search4turn428695search5

Therefore, the paper’s “9,471 × 17” description is strong evidence that the authors loaded the standard UCI CSV representation before removing its export artifacts. This strongly supports that they used the intended UCI dataset rather than a different air-quality dataset. It also reveals that their dataset-description count refers to the **raw CSV shape**, not the analytical sample size. This is an inference based on the exact match between their reported dimensions and the known raw CSV structure. citeturn761139view0turn428695search4

The raw CSV uses a European formatting convention: semicolons separate fields and commas act as decimal separators in columns such as `CO(GT)`, `C6H6(GT)`, `T`, `RH`, and `AH`. That directly explains the paper’s string-to-number conversion step. citeturn428695search3turn138888search9

Missingness is not uniform. `CO(GT)` itself has many `-200` records, and `NMHC(GT)` is especially sparse—public audits of the same file report **8,443 invalid/missing NMHC values**, roughly 90% of the non-empty measurement rows. Reports also identify approximately 1,683 `-200` values in `CO(GT)`. Those counts should be re-measured from the exact file we download in the next task rather than treated as canonical until our local integrity audit confirms them. citeturn138888search0turn138888search1

The dataset is a genuine **time series**, and this matters greatly for evaluation. UCI explicitly classifies it as multivariate time-series data and warns that concept and sensor drift occur. citeturn300789view2

## Critical methodological audit

The paper’s **R² = 0.921 for GBT + Hour is accurately reported** in the abstract, model section, results table, and conclusion. There is no internal discrepancy in the paper about that number. citeturn761139view0turn118733view5turn118733view6

However, that result is only **reported**, not independently reproduced. The paper omits the exact cleaned row count, exact predictor list for every model, partition mechanism, random seed, KNIME version, node configuration, and all hyperparameters. Therefore it is not possible to reconstruct the precise experimental state needed to independently certify 0.921 from the paper alone. citeturn761139view0

A more serious conceptual issue is the use of the term **“forecasting.”** The methodology does not construct a future label such as `CO(t+1)` or `CO(t+24)`. Instead, it appears to predict `CO(GT)` at the same timestamp from contemporaneous features and Hour. The paper’s printed regression expression even includes same-time `PT08.S1(CO)` and `NOx(GT)`. citeturn118733view5

Accordingly, the experiment is better described as **contemporaneous CO concentration estimation or sensor calibration** than genuine future forecasting. This distinction matters for your project report. A true forecast would specify a horizon and ensure that no predictor contains information from that future timestamp.

`PT08.S1(CO)` deserves special attention. It is a sensor specifically nominally targeted to CO, while `CO(GT)` is the certified reference-analyzer measurement. Using `PT08.S1(CO)` to estimate contemporaneous `CO(GT)` is not inherently invalid target leakage if the scientific task is **calibration/estimation from sensor signals**. In fact, that is a reasonable sensor-calibration problem. citeturn300789view2

But the same feature becomes **look-ahead leakage relative to a future-forecasting claim** if we say we are predicting tomorrow’s or next hour’s CO while feeding the model same-hour measurements from the target time. The same caution applies to same-time `NOx(GT)`, `NO2(GT)`, `C6H6(GT)`, or other certified-analyzer measurements. They are legitimate contemporaneous covariates for an estimation study, but operationally questionable predictors for a true forecast unless they are lagged.

The paper’s reported **Random Forest R² of -1.56 and Decision Tree R² of -1.87 are unusually poor** compared with the linear and GBT results. A negative test R² is mathematically possible and means predictions are worse than predicting the test-set mean, but the enormous gap between Random Forest and GBT warrants investigation. citeturn118733view4turn118733view5

Because the authors state that all models used the same partition, the discrepancy cannot be explained by their published narrative as different train/test subsets. More plausible possibilities include learner-specific parameter settings, a KNIME configuration difference, handling of normalized columns, an unintended feature or target configuration, underfitting, or another workflow issue. These possibilities are **hypotheses**, not facts; the missing learner configurations prevent us from resolving them. citeturn118733view6

Normalization is another point to treat carefully. The authors normalize all features. This may affect Linear Regression depending on solver and regularization, but conventional decision trees, Random Forests, and GBTs generally do not require feature scaling because split ordering is invariant under monotonic scaling. Therefore normalization is unlikely by itself to explain the dramatic RF/GBT difference. This reinforces the need to reproduce the workflow rather than simply trusting the model-ranking narrative.

The paper’s claim that Hour improves results is strongest for GBT only in absolute terms, but no **GBT-without-Hour** baseline is reported. Consequently, we cannot isolate how much of the GBT score is caused by Hour versus the change from Random Forest/Linear Regression to GBT. The Linear Regression comparison shows only a very small R² increase, **0.888 → 0.889**, while RMSE improves **0.495 → 0.484** and MAPE **26.3% → 24.6%**. Random Forest actually becomes slightly worse in R² with Hour, **-1.56 → -1.66**. citeturn118733view5

This is an important weakness in the paper’s causal interpretation of the Hour feature. For our project, we should include **GBT without Hour** so that Hour’s contribution can be measured directly.

Another evaluation issue is the likely random 80:20 split. The paper merely says “80:20”; it does not say chronological. If the data were randomly split, measurements from the same day, season, pollution episode, or sensor-drift regime can appear in both train and test sets. Because UCI explicitly describes concept and sensor drift, a random split can produce a substantially easier problem than forecasting later periods from earlier periods. citeturn300789view2turn118733view3

For this reason, the paper’s **0.921 should not be compared directly with a chronological holdout score** unless both evaluations are clearly labeled. Our project should reproduce the likely paper-style random baseline first, then perform a separate leakage-aware chronological evaluation.

MAPE is also questionable for CO because concentrations can be close to zero. Percentage error becomes unstable when the true target is small. We should report it for compatibility with the paper, but prioritize **R², RMSE, and MAE** in our own conclusions.

## Reproducibility audit and experiment specification

The most important distinction for your project is:

**Reported** means the paper explicitly states it.  
**Independently verified** means it can be confirmed from the publisher/UCI primary source.  
**Recommended** means it is our reproducible experimental design, not something claimed by the authors.

| Experiment | Target | Features | Preprocessing | Split | Hyperparameters | Metrics | Paper result | Status / unknowns |
|---|---|---|---|---|---|---|---|---|
| Linear Regression | `CO(GT)` | Sensor + meteorological variables; exact full list not stated | Remove invalid `-200`; decimal conversion; normalize predictors | 80:20 | Not reported | R², MAE, RMSE, MAPE | 0.888 / 0.326 / 0.495 / 26.3% | **Reported**; seed and precise features unknown |
| Linear + Hour | `CO(GT)` | Above + `Hour`; equation explicitly includes T, RH, AH, PT08.S1(CO), NOx(GT), Hour | Same | 80:20 | Not reported | Same | 0.889 / 0.326 / 0.484 / 24.6% | **Reported** |
| Decision Tree | `CO(GT)` | Exact predictor list not stated | Same normalized dataset | 80:20 | Not reported | Same | -1.87 / 2.07 / 2.47 / 94.8% | **Reported**, configuration gap severe |
| Random Forest | `CO(GT)` | Exact predictor list not stated | Same | 80:20 | Number of trees, depth, feature subset, seed not reported | Same | -1.56 / 1.97 / 2.36 / 90.2% | **Reported**, unusually poor |
| Random Forest + Hour | `CO(GT)` | Above + Hour | Same | 80:20 | Not reported | Same | -1.66 / 1.99 / 2.37 / 90.1% | **Reported** |
| GBT + Hour | `CO(GT)` | Exact full list not stated; includes temporal Hour | Same | 80:20 | Iterations, depth, learning rate, seed not reported | Same | **0.921 / 0.254 / 0.407 / 19.3%** | **Reported best**, cannot exactly reproduce from paper alone |
| GBT without Hour | `CO(GT)` | Same predictors minus Hour | Same | Same fixed baseline partition | To be documented | Same | Not reported | **Recommended ablation** |
| Leakage-aware chronological GBT | `CO(GT)` or future-shifted CO depending task | Restrict to operationally valid features | Fit preprocessing on training only | Chronological | Tuned on training/validation only | R², RMSE, MAE, optionally MAPE | N/A | **Recommended improvement experiment** |

The exact paper result table is directly verified from the publisher PDF. citeturn118733view5

The key **reproducibility gaps** are: no random seed, no partition mode, no exact cleaned sample size, no complete feature matrix specification, no model hyperparameters, no KNIME version, no scaler type/range, no statement that normalization parameters were fitted on training only, no code, no serialized KNIME workflow, no supplementary material, no GBT-without-Hour result, and no cross-validation. citeturn761139view0turn118733view7

If we contact the authors, the most useful request would be for the original `.knwf` KNIME workflow plus the exact CSV used. We should specifically ask for the **partition node configuration and seed; complete predictor list; row-filter logic for `-200`; Normalizer settings; Linear Regression learner configuration; Decision Tree depth/minimum node size; Random Forest number of trees, depth, feature sampling, seed; GBT number of models/iterations, tree depth, learning rate, loss and seed; exact KNIME version; final train/test row counts; and whether all transformations were fitted before or after partitioning**. Those items would convert the current approximate reproducibility into exact reproducibility.

## PySpark feasibility on a 12 GB RAM laptop

This dataset is tiny by Spark standards. Even the raw CSV is under 1 MB according to UCI, with fewer than ten thousand meaningful hourly records. Local PySpark on a 12 GB RAM laptop is therefore entirely feasible; the main overhead will be starting the JVM/Spark session rather than training the models. citeturn300789view2

PySpark ML currently provides direct equivalents for all four model families used in the paper: `LinearRegression`, `DecisionTreeRegressor`, `RandomForestRegressor`, and `GBTRegressor`. Spark ML also provides Pipeline abstractions, `VectorAssembler`, scaling transformers, `RegressionEvaluator`, and hyperparameter-tuning tools such as `CrossValidator` and `TrainValidationSplit`. citeturn754813search1turn754813search8turn717322search0

For example, the current `GBTRegressor` exposes parameters including `maxDepth`, `maxBins`, `maxIter`, `stepSize`, `subsamplingRate`, `lossType`, feature-subset strategy, and a random seed. Those are exactly the kinds of settings missing from the original paper and therefore must be explicitly recorded in our project. citeturn754813search0

Spark provides `StandardScaler`, `MinMaxScaler`, `Normalizer`, and `VectorAssembler`. Because the paper merely says “normalised,” without naming the precise operation, our baseline protocol should choose and document one transformation rather than falsely claiming it is the author’s exact method. If we can infer the KNIME Normalizer node configuration later from the original workflow, we can match it precisely. citeturn717322search1

For fairness, preprocessing statistics must be learned from the training data only. If scaling is fitted on the entire dataset before train/test partitioning, test-set information leaks into training. The paper’s diagram appears to place a Normalizer before partitioning, but the visual alone is not sufficient to establish every node’s behavior, so this should be tested rather than asserted. citeturn118733view7

Spark’s random split supports explicit seeds, and Spark’s tuning utilities allow controlled parameter grids. Cross-validation can become expensive because every parameter combination is trained in every fold, but with only ~9k rows this remains practical if we use a modest grid. Spark’s own documentation warns that cross-validation multiplies training cost and recommends choosing parallelism with available resources in mind. citeturn717322search0

For a 12 GB system, a sensible local configuration is a small number of local worker threads and conservative JVM memory rather than trying to use all available RAM. The objective of your **Data Science and Cluster Computing** project should not be to claim this tiny dataset “needs” a cluster. Instead, the value is demonstrating the Spark DataFrame/ML pipeline architecture, reproducible transformations, distributed-compatible estimators, execution plans, caching where appropriate, and optionally a small timing comparison while acknowledging that Spark overhead may dominate at this scale.

Our final experimental design should contain **two clearly separated tracks**. The first is a **paper-reproduction track**, approximating the paper’s 80:20 setup and same-time CO estimation so that our numbers can be compared with its 0.921. The second is an **improvement/robustness track**, using a chronological split, explicit seeds, train-only preprocessing, hyperparameter tuning, Hour ablation, and possibly lagged features for true forecasting. We should never mix those results into one table without labeling the experimental regime.

## Next task: dataset acquisition, integrity audit, and exact baseline protocol

The research-paper examination is now complete enough to proceed. The **next task is not model coding yet**.

The next task should be:

**Acquire the exact official UCI dataset, preserve an untouched raw copy, perform a forensic integrity audit, create the authoritative data dictionary, and freeze the exact baseline reproduction protocol before fitting any model.**

The concrete acceptance criteria are:

1. Download the official UCI Air Quality archive and retain both `AirQualityUCI.csv` and, if useful for cross-checking, `AirQualityUCI.xlsx`; record the source DOI **10.24432/C59K5F**, download date, byte size, and file hash. citeturn300789view2
2. Confirm the raw CSV delimiter, decimal comma convention, header, row count, column count, two empty trailing columns, trailing blank rows, first timestamp, last timestamp, duplicate timestamps, and chronological ordering.
3. Produce an exact per-column audit containing type, unit, minimum, maximum, number of ordinary nulls, number of `-200` sentinels, percentage missing, and number of valid observations.
4. Verify specifically how many valid `CO(GT)` target rows remain after replacing `-200` with null.
5. Determine which predictor columns the paper most plausibly used and construct a **paper-baseline feature set** separately from a **leakage-aware feature set**.
6. Parse `Date + Time` into an exact Spark timestamp and derive `Hour`, verifying that values run from 0 through 23.
7. Decide and freeze the baseline missing-data policy. For the paper-reproduction run, this should mirror deletion as closely as the paper allows; no undocumented imputation should be silently introduced.
8. Freeze two evaluation splits: one reproducible **paper-style 80:20 split with an explicit seed** and one **chronological holdout** for the robustness experiment.
9. Ensure all scalers and any future imputers are fitted only on training data for the rigorous pipeline.
10. Create a written baseline manifest recording target, predictors, dropped columns, row-filter rules, partition method, seed, scaler, model defaults, metrics, and software versions.
11. Do **not** tune models or add optimizations until this manifest is frozen and the baseline dataset is reproducible from the untouched raw file.
12. The task is accepted only when rerunning the preparation process from the raw UCI file yields the same cleaned row count, same feature columns, same split membership, and same audit statistics every time.

Once that dataset-acquisition and integrity-audit stage is complete, the following task will be **PySpark baseline reproduction of the six paper experiments**, starting with Linear Regression and ending with GBT + Hour, before we attempt improvements or claim any superiority over the paper. citeturn761139view0turn754813search1