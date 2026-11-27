# Stage 2 — executed dataset audit

All counts below were measured from the preserved official CSV. No model was trained.

| Check | Observed result |
|---|---:|
| Raw CSV | 9,471 rows × 17 columns |
| Empty export rows | 114 |
| Empty export columns | 2 |
| Hourly observations | 9,357 |
| Missing CO targets | 1,683 |
| Valid CO targets | 7,674 |
| Complete-case baseline | 6,941 |
| Complete-case sensor/weather cohort | 7,344 |

Coverage: 2004-03-10 18:00:00 through 2005-04-04 14:00:00 (source wall-clock time). No invalid or duplicate timestamps; 0 missing hours on the original observation grid. Filtering creates gaps in the modeling cohorts; do not treat adjacent retained rows as adjacent hours.

## Fixed partitions

| Cohort | Policy | Train | Test |
|---|---|---:|---:|
| baseline | random | 5,552 | 1,389 |
| baseline | chronological | 5,552 | 1,389 |
| sensor_only | random | 5,875 | 1,469 |
| sensor_only | chronological | 5,875 | 1,469 |

## Interpretation

The baseline uses 11 predictors plus Hour only for the three Hour experiments. NMHC is excluded because it is extremely sparse. Complete-case deletion retains a shared cohort for all six paper approximations. Feature selection and deletion scope are project assumptions, not recovered KNIME settings.

The sensor/weather cohort uses eight predictors and excludes all reference-analyzer pollutant inputs. It is still same-time estimation, not future forecasting. Its larger sample means scores cannot isolate the effect of feature removal; use the common baseline cohort for that ablation.

The random partition is the provisional paper comparison. The chronological partition measures later-period estimation and must be reported separately. Scaling is deferred to PySpark and fitted on training rows only. No imputation or normalization was performed in Stage 2.

## Source discrepancies

- Raw 9471 x 17 includes 114 empty rows and two empty columns in the acquired CSV.
- Observed nonempty CSV count is 9357; UCI metadata says 9358. Cause is unverified; no row is invented.
- Observed timestamps end April 4, 2005; UCI prose says February 2005.
- UCI API structured fields say no missing values, but its prose documents -200 and the CSV contains them.
- UCI count of 15 variables includes Date, Time and CO target; it is not 15 model predictors.

The official XLSX has matching timestamps but different numeric precision. The CSV is authoritative. SHA-256 values document bytes and detect changes; they are not publisher-signed checksums.

See column_audit.csv for missingness and valid ranges, row_disposition.csv for every original row, dataset_manifest.json for full provenance, and ../docs/baseline_protocol.md for assumptions.
