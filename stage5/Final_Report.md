# Performance Evaluation and Optimization of Air Quality Prediction Models Using Apache PySpark

Student: [Student name] | Roll: [Roll number] | Institution: [Institution]
Course: [Course] | Supervisor: [Supervisor] | Date: [Submission date]

## Abstract

This project evaluates and optimizes carbon monoxide estimation models using Apache PySpark and the official UCI Air Quality dataset. It develops a reproducible approximation of the six KNIME experiments reported by Ashraf and Moradiya, while documenting missing details that prevent exact replication. An integrity audit distinguishes 9,471 raw CSV rows and 17 columns from 9,357 meaningful hourly observations. Complete-case filtering under an explicit, provisional predictor specification yields 6,941 records. Frozen random and chronological partitions each contain 5,552 training and 1,389 test records. Linear regression, decision tree, random forest and gradient-boosted tree models are implemented as training-only preprocessing pipelines. The strongest Stage 3 random-split result is Linear Regression + Hour, with R² = 0.922116 and RMSE = 0.393610 mg/m³. A bounded Stage 4 search evaluates eight boosting and six linear-regression configurations using only outer-training data. Validation-selected GBT reduces random-test RMSE from 0.427217 to 0.400524 mg/m³ (6.25%) and chronological-test RMSE from 0.530764 to 0.518120 mg/m³ (2.38%). Validation-selected ridge regression worsens test RMSE under both policies. Final verification independently recomputes all 16 saved held-out result sets and 28 candidate-validation result sets without retraining. These observations support transparent within-project comparisons, not statistical significance or direct superiority over the paper. The experiment estimates same-time reference CO rather than future CO, reuses previously inspected test sets, and demonstrates Spark pipeline architecture on one local machine rather than cluster scalability.

Keywords: Apache Spark; PySpark ML; air quality; carbon monoxide; reproducibility; gradient boosting; ridge regression; temporal validation.

## 1. Introduction and problem statement

Environmental sensor datasets combine pollutant measurements, sensor responses and meteorological conditions. A useful predictive model must be judged both by its numerical errors and by whether its inputs and evaluation design match the intended use. A model that estimates the current reference-analyzer reading from current sensor measurements solves a different problem from predicting pollution at an unobserved future timestamp. This project makes that distinction explicit rather than treating every regression experiment as forecasting.

The selected paper, “Machine Learning–Driven Carbon Monoxide Prediction: A Case Study Using the UCI Air Quality Dataset,” compares four model families in six configurations using KNIME [1]. It reports Gradient Boosted Trees with Hour as best, at R² = 0.921. However, several operational settings are absent: the complete predictor matrix, the final retained sample, partition mechanism and seed, normalization details and learner hyperparameters. Consequently, numerical reproduction cannot be interpreted as reconstructing the exact original experiment.

The project problem is therefore twofold: first, construct a defensible and auditable PySpark approximation of the stated experiments; second, assess controlled changes against the project’s own frozen baselines. The work emphasizes source-data integrity, fixed memberships, training-only preprocessing and honest reporting of unsuccessful optimization. It asks whether validation-selected settings improve the same model family under matched conditions, not whether changing the task or evaluation can produce a larger score.

The dataset is small enough for a laptop. PySpark is used to demonstrate schema-controlled DataFrame processing, partitioned execution, estimators and transformers, reusable pipelines, model persistence and structured experiment records [8–10]. The project does not claim that fewer than ten thousand observations require distributed computing.

## 2. Objectives and scope

• Verify the exact official CSV representation, missing-value convention and timestamps before modeling.

• Implement all six paper-supported feature variants using four PySpark ML estimator families and explicit provisional settings.

• Preserve common observation cohorts and fixed random/chronological train–test memberships across comparable runs.

• Fit learned preprocessing within training data, including inside every validation fold.

• Run a bounded, predeclared hyperparameter search for GBT + Hour and LR + Hour, retaining both positive and negative outcomes.

• Provide saved predictions, complete parameter maps, metrics, provenance and academic deliverables that can be inspected without retraining.

The scope is supervised contemporaneous regression on the original CSV. It excludes real-time deployment, causal inference, genuinely future-shifted targets, a multi-node cluster benchmark and statistical significance testing. Feature-engineering changes were not mixed into the Stage 4 hyperparameter-only comparison. Student, institution and course details remain placeholders pending submission review.

## 3. Review of the selected research paper

Ashraf and Moradiya published the selected article in The Australian Journal of Artificial Intelligence Review, volume 1, issue 1, in 2025 (DOI 10.67065/f1nggh35) [1]. The preserved publisher PDF is byte-identical to the user-supplied PDF. Its methodology identifies CO(GT) as the target, removes −200 readings from unspecified “critical attributes,” handles decimal commas, normalizes predictors while excluding the target, derives Hour from Date and Time, and states a shared 80:20 split. These are verified statements, not assumptions recovered from model defaults.

The six configurations are LR, LR + Hour, decision tree, random forest, RF + Hour and GBT + Hour. There is no reported GBT-without-Hour or decision-tree-with-Hour result. The printed linear equation names T, RH, AH, PT08.S1(CO), NOx(GT) and Hour, but does not establish a complete predictor list for every model. No learner hyperparameters or KNIME/node versions are given. The paper’s terms “forecasting” and “prediction” do not establish a forecast horizon: the documented covariates appear contemporaneous.

Table 1. Verified paper-reported metrics [1], not project measurements.

| Configuration | R² | MAE | RMSE | MAPE (%) |
|---|---|---|---|---|
| Linear regression | 0.888 | 0.326 | 0.495 | 26.3 |
| LR + Hour | 0.889 | 0.326 | 0.484 | 24.6 |
| Decision tree | -1.87 | 2.07 | 2.47 | 94.8 |
| Random forest | -1.56 | 1.97 | 2.36 | 90.2 |
| RF + Hour | -1.66 | 1.99 | 2.37 | 90.1 |
| GBT + Hour | 0.921 | 0.254 | 0.407 | 19.3 |

MSE is not reported in the paper and is never inserted into the reported table by squaring a rounded RMSE. Although negative R² values are mathematically possible, the paper’s poor tree and forest scores cannot be diagnosed from the available settings. No project parameter was deliberately degraded to reproduce them. The Deep Research examination is preserved as a secondary planning document; its historical citation tokens are not themselves treated as accessible primary sources.

Table 2. Boundary between verified methodology and project assumptions.

| Item | Paper evidence | Project choice / uncertainty |
|---|---|---|
| Cleaning | −200 removed from critical fields | Complete cases across chosen target/predictors; exact scope provisional |
| Predictors | Named covariates and sensor family | 11 numeric predictors; full list provisional |
| Split | 80:20, common partition | Fixed seeded hash ranking; separate chronological policy |
| Normalization | Predictors normalized; target excluded | Training-only MinMaxScaler [0,1]; type provisional |
| Learners | Four families, six variants | Explicit Spark parameters; no known KNIME equivalence |
| Temporal claim | Hour derived; no horizon documented | Same-time estimation, not future forecasting |

## 4. Related work and authentic sources

The UCI data originate from field measurements of a chemical multisensor device. De Vito et al. studied electronic-nose calibration for benzene estimation in an urban pollution-monitoring scenario [3]. That work provides the sensor-calibration context and should not be represented as a prior replication of this project’s CO task. UCI documents cross-sensitivity and drift, which motivates checking a later-period holdout as well as a randomly mixed partition [2].

Breiman’s random forests combine randomized tree predictors and aggregation [4]. Their variance-reduction motivation explains why RF is a reasonable baseline, but does not imply superiority on every sensor dataset or under every depth and feature-sampling setting. Friedman formalized gradient boosting as stagewise function approximation following a loss gradient [5]. The resulting model class motivates testing more rounds, tree complexity, shrinkage and split granularity while controlling validation.

Hoerl and Kennard introduced ridge estimation for nonorthogonal regression problems [6]. Ridge trades variance against bias; it is not guaranteed to improve held-out performance. Zou and Hastie’s elastic net combines L1 and L2 penalties [7], motivating one mixed-penalty candidate alongside several ridge strengths. These methodological sources support the search design; they do not predict the observed magnitude of improvement or worsening.

Zaharia et al. describe Spark as a unified engine for large-scale data processing [8]. The versioned Spark 4.0.1 documentation specifies compatible runtimes and supported ML estimators and pipelines [9,10]. This project uses those APIs locally and separates API/distributed-execution competence from empirical scalability evidence. The paper’s incompletely specified Delhi-study reference is not used to invent an additional comparative result or bibliographic entry.

## 5. Dataset description and data dictionary

The source is UCI Air Quality, repository ID 360, DOI 10.24432/C59K5F [2]. The untouched official ZIP, CSV and XLSX are retained. The dataset comprises hourly averaged responses from five metal-oxide sensors, reference-analyzer pollutant concentrations and meteorological measurements from an Italian urban deployment. CO(GT) is the reference CO concentration in mg/m³; PT08.S1(CO) is a distinct CO-sensitive sensor response. Confusing these columns would misstate both the target and the leakage analysis.

The acquired CSV contains observations from 10 March 2004 at 18:00 to 4 April 2005 at 14:00. Source timestamps have no verified timezone. They are preserved as wall-clock TIMESTAMP_NTZ values; a UTC Spark session setting does not make them observed UTC instants. The official XLSX matches the timestamps and sentinel masks but differs in numeric precision, so it is retained only as a cross-check. The CSV remains authoritative.

Table 3. Data dictionary; units follow UCI documentation [2].

| Variable | Meaning | Unit / encoding | Role |
|---|---|---|---|
| Date / Time | Wall-clock date and time | DD/MM/YYYY; HH.MM.SS | Metadata → timestamp |
| CO(GT) | Reference carbon monoxide | mg/m³ | Target |
| PT08.S1(CO) | CO-sensitive sensor response | Sensor signal; unit unspecified | Predictor |
| NMHC(GT) | Reference non-methane hydrocarbons | µg/m³ | Excluded: highly sparse |
| C6H6(GT) | Reference benzene | µg/m³ | Provisional predictor |
| PT08.S2(NMHC) | NMHC-sensitive sensor response | Sensor signal; unit unspecified | Predictor |
| NOx(GT) | Reference nitrogen oxides | ppb | Provisional predictor |
| PT08.S3(NOx) | NOx-sensitive sensor response | Sensor signal; unit unspecified | Predictor |
| NO2(GT) | Reference nitrogen dioxide | µg/m³ | Provisional predictor |
| PT08.S4(NO2) | NO2-sensitive sensor response | Sensor signal; unit unspecified | Predictor |
| PT08.S5(O3) | Ozone-sensitive sensor response | Sensor signal; unit unspecified | Predictor |
| T | Temperature | °C | Predictor |
| RH | Relative humidity | % | Predictor |
| AH | Absolute humidity | Not clearly specified by UCI | Predictor |
| Hour | Derived timestamp hour | Integer 0–23 | Selected variants only |

All measurement inputs are explicitly represented as doubles; Hour and source IDs are integers. Several UCI declared types are not suitable descriptions of the actual numeric CSV, so the audit records source metadata types separately from modeling types. No unsupported absolute-humidity unit is invented. The complete dictionary and per-column ranges are retained in reports/data_dictionary.csv and reports/column_audit.csv.

## 6. Integrity audit and preprocessing

Table 4. Executed data audit and cohort construction.

| Check | Observed value |
|---|---|
| Raw parsed CSV | 9,471 rows × 17 columns |
| Empty export artifacts | 114 rows; 2 trailing columns |
| Actual hourly observations | 9,357 |
| Missing / valid CO targets | 1,683 / 7,674 |
| Further baseline-predictor exclusions | 733 |
| Complete-case baseline | 6,941 rows |
| Alternative sensor/weather cohort | 7,344 rows; not modeled in Stages 3–4 |
| Invalid / duplicate timestamps | 0 / 0 |
| Missing hours on original observation grid | 0 |
| NMHC missing | 8,443 of 9,357 (90.23%) |

The original CSV uses semicolons as delimiters, decimal commas in numeric fields and dotted clock times. The preparation script parses those conventions explicitly, removes wholly empty export rows/columns, replaces numeric −200 with null and raises errors for malformed numeric values or ambiguous timestamps. It preserves original data-record ordinals as source_row. The target is never imputed. Rows missing the target are excluded before rows missing any selected predictor; the 733 further exclusions therefore do not double-count the 1,683 missing targets.

Complete-case deletion approximates the paper’s described filtering while making the scope explicit. NMHC(GT) is omitted because roughly 90% of observations are missing, but this omission is a project assumption, not a verified paper rule. All six modeled variants use the same resulting cohort; adding Hour does not change row membership. No interpolation, forward fill, outlier removal, label transformation or prediction clipping is performed. Filtering creates gaps, so neighboring retained rows cannot automatically be treated as consecutive hours.

UCI metadata state 9,358 instances, whereas both acquired original files contain 9,357 timestamped records. The difference remains unexplained; no row is fabricated. UCI’s prose endpoint of February 2005 also differs from the measured April endpoint, and structured no-missing-values fields conflict with the −200 markers. The paper’s 9,471 × 17 description matches the raw export shape, not the analytical sample. These discrepancies are documented as source inconsistencies rather than silently “corrected.”

SHA-256 digests, byte counts, acquisition provenance and source URLs identify the exact bytes used. A checksum detects subsequent changes but is not a publisher-signed authenticity guarantee. Rerun tests previously confirmed deterministic preparation and split membership. Stage 5 verifies prior-file hashes and recomputes saved metrics; it does not rerun training or replace historical artifacts.

## 7. Apache Spark architecture and execution environment

![Figure 1. The actual local execution design: one machine, two task threads; no remote executor cluster.](figures/architecture.png)

Python code creates a SparkSession and constructs DataFrame transformations. Py4J mediates calls to the JVM, where Spark SQL plans and ML estimators execute. VectorAssembler is a transformer; MinMaxScaler is an estimator whose fitted model stores training ranges; a regressor estimator produces a prediction model. A Pipeline combines these stages, while PipelineModel persists the learned transformations and predictor. This distinction prevents accidentally refitting a scaler on test data [9,10].

The execution environment is Debian 13, Python 3.12.14, OpenJDK 21.0.13 and PySpark/Spark 4.0.1. Py4J 0.10.9.9, pandas 2.2.3 and NumPy 2.3.5 are recorded. Stage 2 uses pandas for forensic parsing; Stages 3–4 use PySpark for data validation, preprocessing, learning and metric evaluation. The Spark environment is isolated in a project-local virtual environment; no system-wide Python or Java replacement was made. These are observed cloud-runtime properties, not an inspection of the student’s laptop.

The master is local[2], with a verified 2 GiB maximum JVM heap, two input partitions, four SQL shuffle partitions and a 256 MiB driver result limit. Adaptive query execution is disabled in the recorded configuration. Rows are hash-partitioned by source_row and sorted within partitions to stabilize execution order without modifying split membership. Small DataFrames are cached and released, and candidate fits run sequentially. Total memory includes Python, JVM and native overhead beyond the heap limit.

The work demonstrates portable Spark abstractions, not empirical scaling. local[2] executes tasks within one machine and does not test network shuffle, remote executor failure, distributed storage, cluster scheduling or speedup across nodes. A credible cluster study would hold workload and evaluation constant, vary workers and data volume, record wall time and resource use, and quantify overhead. Spark startup may dominate on this small dataset; a pandas/scikit-learn speed advantage or disadvantage was not benchmarked.

## 8. Algorithms and mathematical foundations

### 8.1 Linear regression and regularization

For n observations with predictor vector xᵢ and target yᵢ, linear regression estimates an intercept β₀ and coefficients β. Ordinary least squares minimizes squared residuals. The conceptual elastic-net objective below combines ridge and lasso penalties; α=0 gives ridge, α=1 gives lasso and λ=0 recovers the unregularized objective. The intercept is not penalized. Spark solver-specific internal numerical handling is documented by the versioned implementation rather than inferred from this schematic objective [6,7,10].

ŷᵢ = β₀ + xᵢᵀβ
J(β₀,β) = (1 / 2n) Σᵢ (yᵢ − ŷᵢ)² + λ[(1 − α)‖β‖₂² / 2 + α‖β‖₁]

The Stage 3 LR baseline uses maxIter=100, regParam=0, elasticNetParam=0, fitIntercept=true, standardization=false, tol=10⁻⁶, solver=auto and squared-error loss. Standardization=false is retained because the pipeline already supplies explicit MinMax-scaled inputs; it does not mean the raw predictors are left unscaled. LR has no stochastic seed parameter. Coefficients describe associations conditional on the feature representation, not causal effects of pollutants.

### 8.2 Decision-tree regression

A regression tree partitions feature space recursively, choosing thresholds that reduce within-node squared error. A leaf predicts an average target for observations reaching that leaf. Axis-aligned splits allow nonlinear responses and interactions without assuming a single global linear relation. A typical split minimizes the sum of squared residuals in the proposed child nodes; maxDepth and minimum node size constrain complexity [10].

Split cost = Σᵢ∈L (yᵢ − ȳL)² + Σᵢ∈R (yᵢ − ȳR)²

The baseline uses maxDepth=5, maxBins=32, minInstancesPerNode=1, minInfoGain=0, variance impurity and seed 42. A shallow tree can underfit smooth relationships; a deep tree can fit local noise. Scaling is generally unnecessary for order-based tree splits, but the same explicit train-only preprocessing policy is retained for comparability.

### 8.3 Random forest regression

Random forests average tree predictions while introducing randomness through sampling observations and selecting candidate features at splits [4]. Aggregation can reduce variance when individual trees have imperfectly correlated errors. It does not eliminate bias from shallow trees or limitations of the available predictors. The project uses 20 trees, depth 5, 32 bins, bootstrap=true, subsamplingRate=1, featureSubsetStrategy=onethird and seed 42; other node settings match the tree baseline.

ŷ(x) = (1 / B) Σᵦ₌₁ᴮ Tᵦ(x)

This ensemble-average expression describes the model family. Negative test R² is possible for any regressor, but the project’s positive RF scores do not reveal why the paper’s RF result was strongly negative. Missing KNIME configuration is an unresolved explanation boundary, not evidence of a particular implementation error.

### 8.4 Gradient-boosted regression trees

Gradient boosting constructs an additive predictor sequentially. Each new learner approximates a negative loss gradient; for squared loss this is proportional to the residual. A learning-rate parameter shrinks successive contributions, while tree depth, rounds, split resolution and leaf size control capacity and regularization [5,10]. Unlike bagging, boosting learners depend on the current ensemble’s errors.

rᵢₘ = −∂L(yᵢ,F(xᵢ)) / ∂F(xᵢ)
Fₘ(x) = Fₘ₋₁(x) + ν γₘ hₘ(x)

The Stage 3 GBT configuration uses 20 rounds, depth 5, stepSize=0.1, maxBins=32, minInstancesPerNode=1, minInfoGain=0, subsamplingRate=1, featureSubsetStrategy=all, squared loss and seed 42. The equation is the conceptual stagewise framework, not a claim that every implementation exposes γₘ as a separately tuned parameter. Complete effective Spark parameter maps are saved alongside every fitted pipeline.

## 9. Experimental design and leakage controls

### 9.1 Feature contract and Hour ablation

The baseline vector order is PT08.S1(CO), C6H6(GT), PT08.S2(NMHC), NOx(GT), PT08.S3(NOx), NO2(GT), PT08.S4(NO2), PT08.S5(O3), T, RH and AH. Hour is appended only for E2, E5 and E6. The exact 11-variable baseline list remains provisional: the paper explicitly names some members, identifies the PT08 family and prints a partial equation, but does not specify the full input matrix for all six learners.

CO(GT), copies or transformations of the label, source_row, timestamp, split_key and both split flags are excluded from the assembler. PT08.S1(CO) is a separate sensor signal and can legitimately estimate same-time reference CO. NOx(GT), NO2(GT) and C6H6(GT) require reference-analyzer availability; they may be impractical in an intended low-cost deployment. T, RH and AH require current weather measurements. Hour is known from the timestamp. These availability assumptions are scientifically important even when no direct label column enters the model.

The supported Hour comparisons are LR versus LR + Hour and RF versus RF + Hour, with common records, partitions and family settings. There is no GBT-without-Hour experiment from which to attribute a GBT gain specifically to Hour. Adding Hour can alter a forest’s sampled feature choices as well as adding information, so the observed difference is conditional on the specified algorithm and seed rather than a general causal effect of time of day.

### 9.2 Frozen outer splits

Both policies allocate floor(4N/5)=5,552 of N=6,941 records to training, leaving 1,389 for testing. The random policy ranks SHA-256 of the UTF-8 string “42|YYYY-MM-DDTHH:MM:SS” and assigns the first training-count rows, with source_row as tie-breaker. This seeded pseudorandom ranking is independent of library RNG changes and is not asserted to match KNIME or Spark randomSplit. Spark reads the stored labels; it never draws another outer split.

The chronological policy sorts timestamps and trains on the earliest 5,552 retained observations. Training ends at 30 January 2005 14:00 and testing starts at 15:00. It measures later-period same-time estimation, not prediction of future CO from earlier-only covariates. No lag/window embargo is introduced because no rolling or lagged features are used; temporal dependence nevertheless remains. The two policies define separate experiments and are never intersected or pooled for a headline score.

### 9.3 Train-only preprocessing

x′ⱼ = (xⱼ − min_train,j) / (max_train,j − min_train,j)

MinMaxScaler is fitted only on the relevant training rows and maps their observed feature ranges to [0,1]. Its fitted parameters are then applied to validation or test rows; values outside the learned range are not clipped. Constant training features are handled by Spark’s documented scaler convention, and the learned extrema are saved. The target remains in mg/m³. Scaler ranges are independently verified against the intended fold or full-training records. Model selection fits the whole pipeline separately inside every fold, avoiding normalization leakage.

## 10. Evaluation measures and units

MSE = (1/n) Σᵢ (yᵢ − ŷᵢ)²
RMSE = √MSE
MAE = (1/n) Σᵢ |yᵢ − ŷᵢ|
R² = 1 − [Σᵢ (yᵢ − ŷᵢ)² / Σᵢ (yᵢ − ȳtest)²]

R² is dimensionless; MAE and RMSE are in mg/m³; MSE is in (mg/m³)². RMSE emphasizes large errors more strongly than MAE. R² compares squared error with variation about the evaluation-set mean, so its denominator can differ across split policies. Negative R² means worse squared error than that mean reference, not a negative physical concentration. A constant-target evaluation set has undefined R² and is reported as null rather than forced finite.

A separately recorded training-mean constant predictor is a sanity control. It is distinct from the evaluation mean used in the R² denominator. The random control has R² approximately −0.000913 and RMSE 1.411046 mg/m³; the chronological control has R² approximately −0.031971 and RMSE 1.328739 mg/m³. These controls were not counted among the six paper experiments.

MAPE is retained for paper compatibility: 100 times the mean absolute error divided by nonzero true targets, with the excluded-zero count reported. The retained evaluated targets contain no zeros, but low CO values can still amplify percentage errors. R², RMSE, MAE and MSE are the primary interpretation set. Predictions, including negative linear predictions, are not clipped. Spark aggregate formulas were cross-checked with RegressionEvaluator, and Stage 5 independently recalculates metrics from the saved prediction rows.

## 11. Stage 3 baseline results

Table 5. Stage 3 random: 5,552 train / 1,389 test.

| Model | R² | RMSE | MAE | MSE | MAPE % |
|---|---|---|---|---|---|
| Linear regression | 0.920467 | 0.397756 | 0.258812 | 0.158210 | 19.445 |
| LR + Hour | 0.922116 | 0.393610 | 0.254830 | 0.154929 | 19.324 |
| Decision tree | 0.883908 | 0.480556 | 0.317306 | 0.230934 | 22.074 |
| Random forest | 0.903404 | 0.438352 | 0.286242 | 0.192152 | 21.124 |
| RF + Hour | 0.903963 | 0.437082 | 0.286055 | 0.191041 | 21.190 |
| GBT + Hour | 0.908249 | 0.427217 | 0.274512 | 0.182514 | 19.506 |

Table 6. Stage 3 chronological diagnostic: 5,552 train / 1,389 test.

| Model | R² | RMSE | MAE | MSE | MAPE % |
|---|---|---|---|---|---|
| Linear regression | 0.883234 | 0.446956 | 0.289536 | 0.199770 | 27.459 |
| LR + Hour | 0.886866 | 0.439949 | 0.286913 | 0.193555 | 26.844 |
| Decision tree | 0.851092 | 0.504736 | 0.346468 | 0.254759 | 28.886 |
| Random forest | 0.868843 | 0.473697 | 0.316638 | 0.224389 | 27.956 |
| RF + Hour | 0.870794 | 0.470161 | 0.313043 | 0.221052 | 28.267 |
| GBT + Hour | 0.835339 | 0.530764 | 0.358099 | 0.281711 | 28.271 |

Linear Regression + Hour has the highest observed R² in both Stage 3 policies: 0.922116 for the random split and 0.886866 chronologically. These are rankings under the frozen configuration and not tuned universal winners. GBT + Hour yields 0.908249 and 0.835339, respectively. The paper’s strongly negative tree/forest scores are not reproduced. The exact source of that difference cannot be established from undisclosed original settings.

![Figure 2. Stage 3 R² by model and split policy. The policies have different held-out observations and are interpreted separately.](figures/baseline_r2.png)

Hour raises random-split LR R² by 0.001649 and RF R² by 0.000559. Chronological increases are 0.003633 and 0.001951, respectively. These are small descriptive changes under one seed. RF’s random MAPE changes slightly unfavorably even while its R²/RMSE improve, illustrating why conclusions should not rely on a single metric. No significance interval was computed for these ablations.

## 12. Controlled optimization methodology

Stage 4 freezes a bounded search before fitting: eight GBT configurations and six LR configurations, including the unchanged Stage 3 control in each family. Cleaning, features, outer memberships, scaling policy and target definition remain fixed. No feature-engineering experiment is mixed with these hyperparameter-only changes. GBT changes are chosen to examine capacity, shrinkage, split resolution and leaf size; LR changes examine weak-to-strong ridge and one elastic-net setting.

Table 7. Predeclared GBT candidates; other Stage 3 settings and seed 42 unchanged.

| ID | Depth | Rounds | Step | Bins | Min leaf |
|---|---|---|---|---|---|
| G0 | 5 | 20 | 0.1 | 32 | 1 |
| G1 | 3 | 20 | 0.1 | 32 | 1 |
| G2 | 5 | 60 | 0.1 | 32 | 1 |
| G3 | 5 | 60 | 0.05 | 32 | 1 |
| G4 | 5 | 20 | 0.1 | 64 | 1 |
| G5 | 5 | 20 | 0.1 | 32 | 10 |
| G6 | 3 | 60 | 0.1 | 64 | 5 |
| G7 | 5 | 60 | 0.05 | 64 | 5 |

Table 8. Predeclared linear-regression candidates; other settings unchanged.

| ID | regParam | elasticNetParam | Interpretation |
|---|---|---|---|
| L0 | 0.0 | 0.0 | unchanged Stage 3 control |
| L1 | 0.0001 | 0.0 | weak ridge penalty |
| L2 | 0.001 | 0.0 | small ridge penalty |
| L3 | 0.01 | 0.0 | moderate ridge penalty |
| L4 | 0.1 | 0.0 | stronger ridge penalty |
| L5 | 0.001 | 0.5 | small mixed L1/L2 penalty |

Within the frozen random outer-training set, IDs are ranked by SHA-256 of “1042|source_row”; 4,441 become inner training and 1,111 validation. Only IDs and existing training labels determine this assignment. Chronological selection uses expanding windows within its outer-training set: 3,331 training followed by 1,110 validation rows, then 4,441 training followed by 1,111 validation rows. Every validation timestamp follows its associated training window. Earlier validation rows may enter the next training prefix, which is valid forward validation.

The two chronological validation windows do not overlap. Their saved predictions are pooled to calculate candidate RMSE; fold R² values are not simply averaged. Minimum pooled validation RMSE selects the configuration within each family and policy. Ties within 10⁻¹² favor earlier candidate order, with the unchanged control first. This makes it possible to retain the baseline if extra complexity is unsupported. Forty-two validation fits cover 14 configurations under one random holdout and two forward folds.

All four selections are persisted in selection_lock.json, with configuration and candidate-result hashes, before any Stage 4 final-test evaluation. Each selected pipeline is then refitted on all 5,552 outer-training rows and evaluated once on its original 1,389 test rows. No post-test replacement or expansion of the search is allowed. Stage 3 results had already been inspected, so the final tests are not completely blind even though their metrics were not used by the Stage 4 selection function.

![Figure 3. Actual training-only validation RMSE for every frozen candidate. Highlighting denotes the selected minimum for each family/policy.](figures/validation_candidates.png)

## 13. Stage 4 results and matched comparisons

Table 9. Final selected configurations and test metrics; Hour included in all rows.

| Policy / model | ID | R² | RMSE | MAE | MSE |
|---|---|---|---|---|---|
| random / GBT | G2 | 0.919356 | 0.400524 | 0.253323 | 0.160419 |
| random / Ridge LR | L2 | 0.916863 | 0.406668 | 0.267759 | 0.165379 |
| chronological / GBT | G7 | 0.843091 | 0.518120 | 0.349845 | 0.268448 |
| chronological / Ridge LR | L2 | 0.883619 | 0.446219 | 0.302348 | 0.199111 |

Table 10. Change against the same model’s own Stage 3 baseline.

| Policy / model | Baseline R² | ΔR² | Baseline RMSE | ΔRMSE | RMSE % |
|---|---|---|---|---|---|
| random / GBT | 0.908249 | +0.011107 | 0.427217 | -0.026693 | -6.25% |
| random / LR | 0.922116 | -0.005253 | 0.393610 | +0.013058 | +3.32% |
| chronological / GBT | 0.835339 | +0.007752 | 0.530764 | -0.012645 | -2.38% |
| chronological / LR | 0.886866 | -0.003248 | 0.439949 | +0.006270 | +1.43% |

Random GBT selects G2: 60 rounds, depth 5, step 0.1, 32 bins and minimum leaf size 1. Its RMSE decreases by 6.25% relative to its own Stage 3 control. Chronological GBT selects G7: 60 rounds, depth 5, step 0.05, 64 bins and minimum leaf size 5; its RMSE decreases by 2.38%. Both linear-regression searches select L2, ridge regParam=0.001 with elasticNetParam=0. This improves validation selection criteria but worsens final-test RMSE by 3.32% randomly and 1.43% chronologically. Those unsuccessful test outcomes are retained.

Table 11. Selection metrics, validation-to-test gap and runtime.

| Policy / model | Val. R² | Val. RMSE | Test−val RMSE | Search + final s |
|---|---|---|---|---|
| random / GBT | 0.913273 | 0.438121 | -0.037597 | 149.50 |
| random / LR | 0.889864 | 0.493720 | -0.087053 | 16.88 |
| chronological / GBT | 0.836890 | 0.686460 | -0.168340 | 232.07 |
| chronological / LR | 0.877224 | 0.595569 | -0.149350 | 19.42 |

The complete Stage 4 optimization takes approximately 438.50 seconds in the observed runtime, including shared setup, 42 validation fits and four final refits. Per-family search-plus-final timings exclude shared setup. They are execution records, not a controlled speed benchmark. Validation-to-test gaps also reflect more training rows in the final refit and different target distributions/time periods; a lower test RMSE does not by itself prove absence of overfitting.

![Figure 4. Matched test RMSE before and after validation-selected optimization. Lower bars indicate smaller error; no statistical significance is asserted.](figures/matched_test_rmse.png)

## 14. Contextual comparison with the original paper

Table 12. Paper versus Stage 3 random results; contextual rather than controlled.

| Configuration | Paper R² | Project R² | Paper RMSE | Project RMSE |
|---|---|---|---|---|
| Linear regression | 0.888 | 0.920467 | 0.495 | 0.397756 |
| LR + Hour | 0.889 | 0.922116 | 0.484 | 0.393610 |
| Decision tree | -1.87 | 0.883908 | 2.47 | 0.480556 |
| Random forest | -1.56 | 0.903404 | 2.36 | 0.438352 |
| RF + Hour | -1.66 | 0.903963 | 2.37 | 0.437082 |
| GBT + Hour | 0.921 | 0.908249 | 0.407 | 0.427217 |

The paper reports GBT + Hour R² = 0.921, RMSE = 0.407 and MAE = 0.254 [1]. The tuned project random GBT obtains R² = 0.919356, RMSE = 0.400524 and MAE = 0.253323. A smaller RMSE accompanied by a smaller R² across different studies is possible because R² depends on the target variance of the evaluation set. Without the same rows and target distribution, this is not a contradiction or proof of superiority.

The project’s Stage 3 LR + Hour R² = 0.922116 is numerically above the paper’s reported best value, but it does not establish that the paper has been beaten. Predictor availability, complete-case selection, split membership, scaling and learner implementations differ or are unknown. Within-project Stage 4 comparisons are better controlled because each tuned model shares those conditions with its own baseline. Chronological diagnostics are not paired with the paper’s unknown partition in the comparison table.

## 15. Discussion: evidence and hypotheses

### 15.1 Why GBT improved in the matched tests

Evidence: the random selected configuration changes only the number of boosting rounds from 20 to 60, holding its recorded other settings, features and outer split fixed. Its validation RMSE is lower than the unchanged control and its final-test RMSE falls by 0.026693 mg/m³. The chronological selected configuration changes several settings together and also lowers final-test RMSE. These statements follow directly from saved parameter maps and predictions.

Plausible explanation: additional sequential residual-fitting rounds can reduce underfitting in the random baseline, consistent with the boosting framework [5]. Smaller steps and larger leaves may moderate variance while finer bins allow different thresholds. However, the chronological G7 arm changes rounds, step size, bins and leaf minimum together, so it cannot identify the contribution of each parameter separately. No bias–variance decomposition, repeated-seed interval or causal attribution was measured. The explanatory mechanisms remain hypotheses consistent with, rather than established by, the outcomes.

### 15.2 Why ridge LR worsened after validation selection

Evidence: regParam=0.001 is selected by the training-only criterion for both policies, yet test RMSE increases relative to unregularized LR + Hour. No candidate is substituted after observing the test result. Consequently, the experiment demonstrates a validation-to-test transfer failure for these chosen ridge settings rather than a general failure of ridge regression.

Plausible explanations include shrinkage bias, sensitivity of a penalty to the MinMax feature representation, finite-sample variation in the selected holdout, and changing relationships over time. Correlated chemical and meteorological predictors could make regularization useful in some settings, but no condition-number or variance-inflation analysis was performed here. It would therefore be unjustified to claim that measured multicollinearity, or any single factor, caused the worsening. Ridge’s bias–variance tradeoff permits this outcome [6].

### 15.3 Random versus chronological behavior

All six Stage 3 chronological R² values are lower than their random counterparts. The later-period test set has a different distribution and the random split mixes timestamps across pollution episodes and drift regimes. UCI’s sensor-drift context makes temporal instability plausible [2,3], but these two holdouts cannot distinguish drift from seasonality, covariate shift, missingness selection or ordinary sampling variation. A chronological holdout is a useful robustness diagnostic, not a controlled measurement of a single drift mechanism.

## 16. Reproducibility, uncertainty and limitations

Reproducibility is supported at several levels: unchanged official source bytes; documented parsing and exclusions; frozen row memberships; explicit feature order and hyperparameters; training-only learned preprocessing; saved models and predictions; environment records; and independent metric recalculation. Stage 5 verifies 690 preceding artifacts, 16 held-out result sets, 28 candidate-validation sets, fitted model metadata, scaler ranges and selection-log ordering. No training or tuning is performed during this final verification.

Historical test records show 13 Stage 2 tests, 18 Stage 3 tests and 13 Stage 4 tests. The Stage 3 run additionally reran all 13 Stage 2 tests, explaining its recorded total of 31. These counts describe prior executed suites and are not falsely represented as all rerun in Stage 5. A Stage 3 integration test refits RF; final-stage demonstration commands deliberately avoid that test suite when no retraining is intended.

The test sets were examined in Stage 3 and again in Stage 4. Although the bounded search did not use their scores for programmatic selection, prior awareness can influence research choices. The resulting evaluation is not a completely blind estimate of future performance. One seed, a small bounded candidate set and a limited number of time windows do not quantify uncertainty. No p-value, bootstrap interval or significance claim is reported. The 1% RMSE-reduction threshold was only a descriptive reporting convention, not a scientifically validated minimum important difference.

Complete-case deletion can alter the distribution of retained observations. Reference-analyzer covariates limit low-cost deployment; timestamps lack a verified timezone; true forecasting would need an explicit horizon and availability-aligned inputs. Exact paper replication remains blocked by missing original settings. Model serialization and fixed seeds reduce variation but do not guarantee bit-for-bit predictions on every hardware/library combination. Hash checks preserve history but do not independently authenticate a publisher.

The local[2] execution cannot establish horizontal scalability. No additional nodes, network, distributed-storage bottlenecks or failure scenarios were tested. Runtime and memory settings show that the work is resource-conscious for a 12 GB laptop; they do not prove that Spark is faster than simpler local alternatives. Nonfatal Hadoop fallback, unregularized-LR, plan-display and socket warnings are preserved in logs rather than hidden as successful configuration changes.

## 17. Conclusion and future scope

The project produces a reproducible PySpark approximation of the selected air-quality study and a controlled optimization of two matched model families. The audit resolves raw-export artifacts, defines a 6,941-row modeling cohort and preserves independent random and chronological protocols. Stage 3 favors LR + Hour under both observed partitions. Stage 4 produces matched GBT RMSE reductions of 6.25% and 2.38%, while the selected ridge penalty worsens held-out errors. Reporting both outcomes is central to the project’s scientific contribution.

These observations support the value of explicit validation and preserved experimental evidence. They do not establish a universally best algorithm, statistical significance, a future-forecasting capability or superiority over the paper. The useful academic result is a transparent distinction between what was reported, what was measured and what remains provisional.

Future work, not executed here, could obtain the original KNIME workflow; evaluate a sensor-only feature set on a common cohort; add a controlled GBT Hour ablation; use repeated temporal evaluation with dependence-aware uncertainty; construct a genuine forecast horizon using only origin-time information; and benchmark multi-node Spark with varied workloads. Any new tuning should reserve an untouched future test period or new dataset rather than repeatedly optimizing against the present holdouts.

## References

[1] M. Ashraf and K. Moradiya, “Machine Learning–Driven Carbon Monoxide Prediction: A Case Study Using the UCI Air Quality Dataset,” The Australian Journal of Artificial Intelligence Review, vol. 1, no. 1, 2025. doi: 10.67065/f1nggh35. https://doi.org/10.67065/f1nggh35

[2] S. De Vito, Air Quality [Dataset], UCI Machine Learning Repository, 2008. doi: 10.24432/C59K5F. https://archive.ics.uci.edu/dataset/360/air+quality

[3] S. De Vito, E. Massera, M. Piga, L. Martinotto, and G. Di Francia, “On field calibration of an electronic nose for benzene estimation in an urban pollution monitoring scenario,” Sensors and Actuators B: Chemical, vol. 129, no. 2, pp. 750–757, 2008. doi: 10.1016/j.snb.2007.09.060.

[4] L. Breiman, “Random Forests,” Machine Learning, vol. 45, no. 1, pp. 5–32, 2001. doi: 10.1023/A:1010933404324.

[5] J. H. Friedman, “Greedy function approximation: A gradient boosting machine,” The Annals of Statistics, vol. 29, no. 5, pp. 1189–1232, 2001. doi: 10.1214/aos/1013203451.

[6] A. E. Hoerl and R. W. Kennard, “Ridge Regression: Biased Estimation for Nonorthogonal Problems,” Technometrics, vol. 12, no. 1, pp. 55–67, 1970. doi: 10.1080/00401706.1970.10488634.

[7] H. Zou and T. Hastie, “Regularization and Variable Selection Via the Elastic Net,” Journal of the Royal Statistical Society, Series B, vol. 67, no. 2, pp. 301–320, 2005. doi: 10.1111/j.1467-9868.2005.00503.x.

[8] M. Zaharia et al., “Apache Spark: A Unified Engine for Big Data Processing,” Communications of the ACM, vol. 59, no. 11, pp. 56–65, 2016. doi: 10.1145/2934664.

[9] Apache Software Foundation, “Spark 4.0.1 Documentation,” version 4.0.1. https://spark.apache.org/docs/4.0.1/ (accessed 12 November 2026).

[10] Apache Software Foundation, “Classification and regression — Spark ML,” version 4.0.1. https://spark.apache.org/docs/4.0.1/ml-classification-regression.html (accessed 12 November 2026).

Source note: journal metadata for references [1] and [3]–[8] were verified through Crossref; [2] is supported by the preserved official UCI metadata and archive; [9]–[10] were retrieved from the versioned official documentation. Source metadata snapshots are included in stage5/sources/. The project’s measured results cite local evidence paths in the appendices rather than being attributed to unrelated literature. The user’s Deep Research report is a preserved, unpublished examination document, not an invented journal reference.

## Appendix A. Reproducibility commands and evidence map

Commands below assume a shell opened in CO_PySpark_Project/. The existing .venv-stage3 environment is used for Spark. Stage 5 verification and the default demonstration do not fit models. Commands that reproduce training are provided for a separate future rerun and were not executed in Stage 5. Historical result folders must never be overwritten.

```text
python stage5/verify_evidence.py
```

```text
.venv-stage3/bin/python -m stage5.demo --model random_G2
```

```text
# Optional future full rerun, not executed during Stage 5:
.venv-stage3/bin/python -m stage3.train --run-name review_baseline_01
.venv-stage3/bin/python -m stage4.optimize --run-name review_optimization_01
```

Table A1. Evidence paths relative to the project root.

| Evidence | Path |
|---|---|
| Untouched source and provenance | data/raw/; config/source_lock.json |
| Audit and dictionary | reports/dataset_manifest.json; reports/column_audit.csv |
| Feature/split assumptions | config/baseline_protocol.json; docs/paper_dataset_mapping.md |
| Baseline metrics and models | stage3/runs/baseline_v1/ |
| Candidate and final optimization evidence | stage4/runs/controlled_v1/ |
| Final verification | stage5/evidence/scientific_verification.json |
| Original paper and examination | references/research_paper.pdf; references/deep_research_report.md |

On a new machine, recreate the project-local Python 3.12 environment with stage3/requirements-lock.txt and use Java 17 or 21. The tested combination uses Java 21. The provided local demonstration guide contains platform-specific command syntax and a seven-minute walkthrough. New runs must use new names. Rebuilding Stage 2 in the original directory can replace historical manifests; use a separate copy if that stage needs revision.

## Appendix B. Project structure and submission review

```text
CO_PySpark_Project/
  data/raw/              Official archive, CSV, XLSX, metadata
  data/prepared/         Frozen observations and cohorts
  config/                Source lock and baseline protocol
  reports/               Executed Stage 2 audit
  references/            Original paper and examination report
  stage3/                Baseline code, logs, models and results
  stage4/                Search protocol, candidates and final models
  stage5/                Report, slides, demonstration and viva
  tests/                 Original Stage 2 tests
  .venv-stage3/          Local environment (excluded from ZIP)
```

Before submission, replace the title-page and presentation identity placeholders, verify institutional formatting requirements, review references and speaker notes, and disclose the scope of computational assistance according to university policy. This package is supplied for student and supervisor review, not submitted automatically. The original source data, code, metrics and model files are preserved. The final inventory records file sizes and checksums for exported deliverables.
