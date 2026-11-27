# Stage 2 review

Stage 2 is complete. No ML model was trained or tuned, and no system software was installed or upgraded.

## Verified findings

- Official UCI archive, original CSV and XLSX are preserved, with URLs, acquisition record, byte sizes and SHA-256 checksums.
- CSV: 9,471 parsed rows × 17 columns; 114 empty rows and two empty columns; 9,357 hourly observations.
- Coverage: 2004-03-10 18:00 to 2005-04-04 14:00, source wall-clock time. Zero invalid timestamps, duplicate timestamps or missing hours in the original observation grid.
- Missing CO targets: 1,683. Valid targets: 7,674. NMHC missing: 8,443 of 9,357 observations.
- PROVISIONAL 11-predictor complete-case baseline: 6,941 rows; both 80:20 policies have 5,552 train / 1,389 test rows.
- PROVISIONAL eight-predictor sensor/weather cohort: 7,344 rows; 5,875 train / 1,469 test rows.
- The XLSX has matching timestamps and sentinel masks, but different numeric precision. Only the CSV is used to prepare model inputs.
- The user-uploaded PDF and publisher PDF are byte-identical. The supplied research report and paper methodology/results were examined.

## Validation performed

- 13 unittest tests passed, covering source integrity, raw-file preservation, parsing, missingness, cohort selection, chronological separation, fixed membership, malformed inputs and full rerun reproducibility.
- All six notebook code cells executed locally. The Colab UI/download callback was not exercised.
- The notebook made a fresh official download; all three prepared CSVs matched the main project byte-for-byte.
- Audit peak resident memory: 91,312 KiB (about 89 MiB) in this Linux environment.

## Environment

Cloud runtime: Debian 13, Python 3.12.14, OpenJDK 21.0.13, pandas 2.2.3, NumPy 2.3.5 and openpyxl 3.1.5. PySpark is absent.
The laptop itself was not inspected. PROVISIONAL Stage 3 setup: Python 3.12, Java 21, PySpark 4.0.1, local[2], 2 GB driver memory and four shuffle partitions. No installation was performed.

## Unresolved and PROVISIONAL

UCI's stated 9,358 instances differ from the observed 9,357; the cause remains unknown. UCI's February 2005 endpoint and structured no-missing-values fields contradict the acquired timestamps and sentinels.

The paper does not establish the exact predictor matrix, cleaned sample size, complete deletion rule, split mechanism/seed, scaler type/fitting scope, model parameters or KNIME versions. The proposed baseline fixes these choices for reproducibility while marking them PROVISIONAL. Its complete-case scope, 11 features, SHA-256 random ranking with seed 42, chronological policy, and future train-only MinMax scaling require scientific review before Stage 3.

The task is contemporaneous CO estimation. No future label is created. Reference-analyzer covariates require availability at prediction time; all target copies, row identifiers and split flags are excluded from features. Random and chronological scores must remain separate. The paper's 0.921 R² is a reported value, not a result obtained here.

## Readiness

Ready for Stage 2 review and subsequent PySpark implementation once the proposal is accepted. Stage 3 is not started. Begin with Linear Regression, then execute the other five paper configurations using the fixed cohort and split flags. Do not tune or claim improvement yet.
