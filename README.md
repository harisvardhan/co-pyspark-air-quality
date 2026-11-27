# CO prediction with PySpark — Stage 2

Stage 2 is implemented and executed. This project preserves the official UCI data,
audits the original CSV, and prepares reproducible inputs for the six paper
experiments. **No ML model has been trained or tuned.** Experimental choices are
**PROVISIONAL**, versioned for review rather than claimed as exact reproduction.

Paper: Ashraf & Moradiya, *Machine Learning–Driven Carbon Monoxide Prediction:
A Case Study Using the UCI Air Quality Dataset*, DOI
[10.67065/f1nggh35](https://doi.org/10.67065/f1nggh35).
The publisher PDF is byte-identical to the user-uploaded PDF. Both the paper and
the user's research examination report were read before finalizing this proposal.

## Verified outputs

| Check | Result |
|---|---:|
| Original CSV, parsed | 9,471 rows × 17 columns |
| Empty export rows / columns | 114 / 2 |
| Actual hourly observations | 9,357 |
| CO target missing / valid | 1,683 / 7,674 |
| Proposed complete-case baseline | 6,941 |
| Baseline train / test, each split policy | 5,552 / 1,389 |
| Sensor/weather complete-case cohort | 7,344 |
| Sensor/weather train / test, each policy | 5,875 / 1,469 |
| Original invalid / duplicate timestamps | 0 / 0 |

Coverage is 2004-03-10 18:00 through 2005-04-04 14:00, source wall-clock time.
The original series has no missing hours. Filtering creates gaps in the prepared
cohorts. UCI's 9,358-instance metadata does not equal the observed 9,357 records.
See [the executed audit](reports/audit_summary.md) and
[the complete manifest](reports/dataset_manifest.json).

## Run locally

Use Python 3.11 or 3.12 (3.12.14 was tested). The project does not need Java or Spark
for Stage 2. From this directory:

```bash
python -m venv .venv
# Linux/macOS:
source .venv/bin/activate
# Windows PowerShell alternative: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python inspect_environment.py
python stage2_audit.py
python -m unittest discover -s tests -v
python stage2_audit.py --package
```

The ZIP is written beside the project directory, not inside it. Existing raw
files are validated and left untouched. The included raw archive and metadata
make reruns work offline. Missing inputs are downloaded from UCI. A changed source
hash or conflicting extracted file stops preparation; review the change before
deliberately creating a new source/protocol version.

**Do not use `observations.csv` directly as model input:** it retains missing
values for audit. Use `baseline_rows.csv` and the explicit feature whitelist in
`config/baseline_protocol.json`. The target is `co_gt`; `source_row`, `timestamp`,
`split_key`, and split flags must never enter the feature vector. `hour` is included
only in E2, E5, and E6. Read split labels from disk; do not call `randomSplit` again.

## Colab option

Upload `notebooks/Stage2_Audit.ipynb` to Colab and run the cells in order. It embeds
the scripts, configuration and documentation, downloads the official dataset,
executes the audit/tests, and offers the generated ZIP for download. It does not
train models. The notebook's Python cells were executed locally; the Colab UI
itself was not exercised. Installing the pinned dependencies is optional if the
runtime already has compatible packages; the manifest records actual versions.
Exact verification should use the pinned versions. If pip changes loaded packages,
restart the notebook runtime before running the audit cells.

If automatic download is unavailable, upload the **official UCI archive** and
`uci_metadata.json` from this delivered package to `CO_PySpark_Project/data/raw/`
and rerun. Downloading an output ZIP does not repair a failed source download.
The bootstrap notebook regenerates the core code, data, tests and reports;
the delivered package additionally contains the paper and supplied research report.

## Project layout

```text
CO_PySpark_Project/
  stage2_audit.py                 acquisition, parsing, audit, preparation, packaging
  inspect_environment.py         read-only OS/Python/Java/package inspection
  requirements.txt               pinned Stage 2 dependencies
  requirements-spark.txt         optional, PROVISIONAL Stage 3 dependencies
  config/
    source_lock.json             expected archive/CSV/XLSX SHA-256 values
    baseline_protocol.json       versioned PROVISIONAL experiment specification
  data/raw/                      original ZIP, CSV, XLSX, UCI metadata, acquisition record
  data/prepared/                  observations, baseline rows, sensor/weather rows
  reports/                       audits, data dictionary, manifest, test and runtime logs
  docs/                          paper mapping, protocol, Stage 3 handoff
  tests/                         unittest regression and failure-path tests
  notebooks/Stage2_Audit.ipynb     standalone Colab bootstrap
  references/                    paper PDF, user report and reference provenance
  CHECKSUMS.sha256                final delivered-file checksums
```

## Environment and 12 GB laptop guidance

The execution environment has Debian 13, Python 3.12.14 and OpenJDK 21.0.13.
Pandas 2.2.3, NumPy 2.3.5 and openpyxl 3.1.5 are installed; **PySpark is missing**.
These are cloud runtime observations, not an inspection of your laptop.

PROVISIONAL Stage 3 recommendation: retain Python 3.12 and Java 21, add
`pyspark==4.0.1` in the project virtual environment when Stage 3 is authorized.
[Spark 4.0.1 documentation](https://spark.apache.org/docs/4.0.1/) supports
Java 17/21 and Python 3.9+. Use `local[2]`, 2 GB driver memory and four shuffle
partitions. Set driver memory before JVM startup. Avoid concurrent Spark sessions,
large tuning grids and unnecessary caching. This small dataset demonstrates Spark
architecture; it does not require a cluster. Spark compatibility is documented,
but Spark installation/startup has not been tested in Stage 2. No system packages
were installed or upgraded.

## Review before Stage 3

Review the proposed 11 predictors, deletion scope, fixed split policies and
train-only MinMax scaling. The paper omits enough settings that exact KNIME
reproduction is unresolved. Its R² = 0.921 is a reported benchmark, not our result.
The prepared data supports same-time estimation; it does not constitute future
forecasting. See [the protocol](docs/baseline_protocol.md),
[paper mapping](docs/paper_dataset_mapping.md), and
[handoff](docs/stage3_handoff.md). Stop here until this Stage 2 proposal is reviewed.

## Attribution and source notes

Dataset: De Vito, S. (2008), *Air Quality*, UCI Machine Learning Repository,
DOI [10.24432/C59K5F](https://doi.org/10.24432/C59K5F).
The archived UCI metadata includes historical research-only prose; the supplied
research report describes the current page's CC BY 4.0 label. These source statements
are preserved rather than silently reconciled. This package is for the requested
academic research. The paper and dataset retain their own attribution and terms.
