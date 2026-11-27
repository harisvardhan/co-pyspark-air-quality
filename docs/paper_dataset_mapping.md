# Paper-to-dataset mapping and unresolved discrepancies

Evidence sources: the preserved publisher PDF (identical to the uploaded PDF),
the user's research examination report, UCI API snapshot and original CSV/XLSX.
All claims about computed counts refer to this downloaded CSV. The appendix
images are not used to infer unreadable node settings.

| Raw variable | Paper evidence | Stage 2 proposal |
|---|---|---|
| CO(GT) | Explicit target, §3.1 | Target, mg/m³; never a predictor |
| Date, Time | Combined to derive Hour, §3.3 | Timestamp audit and splits; derive Hour |
| PT08.S1(CO) | Named in equation, §5 | PROVISIONAL predictor in both cohorts |
| PT08.S2(NMHC) | PT08 family mentioned, §3.1; exact use unknown | PROVISIONAL predictor in both cohorts |
| PT08.S3(NOx) | PT08 family mentioned; exact use unknown | PROVISIONAL predictor in both cohorts |
| PT08.S4(NO2) | PT08 family mentioned; exact use unknown | PROVISIONAL predictor in both cohorts |
| PT08.S5(O3) | PT08 family mentioned; exact use unknown | PROVISIONAL predictor in both cohorts |
| T, RH, AH | Named in §3.1, §4.1 and equation | PROVISIONAL predictors in both cohorts |
| NOx(GT) | Named in §3.1 and equation | PROVISIONAL baseline only |
| NO2(GT) | Named in §3.1; exact model use unknown | PROVISIONAL baseline only |
| C6H6(GT) | Not in the printed equation; exact use unknown | PROVISIONAL baseline only |
| NMHC(GT) | Exact use not specified | PROVISIONALLY exclude: 90.23% missing |
| Unnamed: 15, Unnamed: 16 | No meaningful measurements | Remove empty export columns |
| Hour | Explicit, §3.3; listed for three experiments | E2, E5, E6 only |

The authoritative data dictionary is `reports/data_dictionary.csv`. It preserves
UCI descriptions, units and declared types separately from the proposed Spark
types. UCI declares several measured sensor signals categorical and CO integer;
the actual CSV includes continuous numeric measurements, so all measurement
columns are represented as doubles. Date/Time are merged; Hour is integer.
No unsupported absolute-humidity unit is invented.

| Issue | Verified facts | Resolution or remaining uncertainty |
|---|---|---|
| Dimensions | Paper: 9,471 × 17. CSV: exactly that raw shape. | Includes 114 all-empty rows and two all-empty columns; not model sample size. |
| Meaningful count | CSV and XLSX: 9,357 timestamped records. UCI metadata: 9,358. | One-record metadata discrepancy remains unexplained; no synthetic correction. |
| Feature count | UCI calls 15 columns “features.” | That includes Date, Time and CO target; baseline predictor count is an explicit choice. |
| Coverage | CSV: March 10, 2004 through April 4, 2005; paper says March–April. | UCI prose ends in February 2005; actual timestamps govern. |
| Missingness | CSV has -200; UCI prose documents it. | UCI structured metadata says “no” missing values; audit uses measured markers. |
| Numeric precision | XLSX timestamps and sentinel masks match CSV. Numerous numeric values differ. | CSV remains authoritative; `xlsx_comparison.csv` quantifies differences. |
| CSV conventions | Semicolon delimiter, decimal commas, dotted time. | Parse explicitly; prepared files use commas and decimal points. |
| Cleaned sample | Paper does not give retained sample count or all critical fields. | Our 6,941 is a PROVISIONAL complete-case cohort, not the paper's verified cohort. |
| Features | Named variables and equation do not prove the full matrix. | Proposed 11-variable baseline and eight-variable alternative remain PROVISIONAL. |
| Partition | Paper gives 80:20 and shared partition only. | Random/chronological mode, seed and membership are unknown. We preserve both policies. |
| Normalization | Paper normalizes predictors, excludes target. | Type, range and fitting scope unknown; train-only MinMax is PROVISIONAL. |
| Learners | Four named families, six listed experiments. | Hyperparameters, KNIME/node versions and effective defaults unknown. |
| Forecasting claim | Same-time predictors and Hour, no horizon/shift documented. | Describe our task as contemporaneous estimation, not future forecasting. |
| Hour benefit | No GBT-without-Hour result in paper. | A GBT Hour ablation is a later improvement-stage experiment, not one of the six. |
| Scores | Table reports best GBT + Hour R² = 0.921. | Not independently reproduced; no Stage 2 model result exists. |

The most useful missing artifact is the original `.knwf` workflow, with its row
filters, exact predictors, partition settings, normalizer and learner parameters.
No author contact was made. Missing settings remain unresolved; none were inferred
as verified defaults from screenshots or unusually poor tree-model scores.
