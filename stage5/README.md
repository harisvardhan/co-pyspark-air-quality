# Stage 5 — final verification and academic deliverables

Review copy, prepared 12 November 2026. No submission, model training or tuning
was performed in this stage. Stage 2–4 source files, datasets, splits, results
and fitted models are preserved.

## Start here

| File | Purpose |
|---|---|
| `Final_Report.pdf` | 18-page academic report for review |
| `Final_Report.docx` | Editable report, including student/institution placeholders |
| `Final_Report.md` | Editable plain-text report source |
| `Project_Presentation.pptx` | 15-slide presentation with speaker notes |
| `Project_Presentation.pdf` | Slide PDF for viewing/export |
| `Presentation_Script.md` | Slide-by-slide speaking script |
| `Demo_Guide.md` | Exact local commands, setup and seven-minute demo plan |
| `Viva_Preparation.md` | 40 technical questions and concise answers |
| `figures/` | Four charts/diagrams in PNG and SVG |
| `evidence/` | Scientific verification, preservation hashes, demo and document checks |
| `sources/` | Verified citation metadata and official Spark documentation snapshots |
| `FILE_INVENTORY.csv` | Package member paths, sizes and SHA-256 hashes |
| `CO_PySpark_Project_Final.zip` | Complete project with prior evidence and Stage 5 |
| `PACKAGE_SHA256.txt` | Final ZIP checksum |

## Verified findings

The user-provided summary agrees with saved outputs. Independent recalculation
covers 16 held-out result sets and 28 candidate validation sets; 16 fitted pipeline
metadata sets, frozen memberships, training-only scaling and selection order were
checked. All 690 prior artifacts remain byte-for-byte unchanged. Five saved-model
predictions were reproduced after removing the target column from inference.

| Model/policy | Stage 3 R² | Stage 4 R² | Stage 3 RMSE | Stage 4 RMSE |
|---|---:|---:|---:|---:|
| GBT + Hour, random | 0.908249 | 0.919356 | 0.427217 | 0.400524 |
| GBT + Hour, chronological | 0.835339 | 0.843091 | 0.530764 | 0.518120 |
| LR + Hour, random | 0.922116 | 0.916863 | 0.393610 | 0.406668 |
| LR + Hour, chronological | 0.886866 | 0.883619 | 0.439949 | 0.446219 |

RMSE units are mg/m³. GBT RMSE decreases 6.25% randomly and 2.38%
chronologically; selected ridge LR worsens. The task is contemporaneous CO
estimation. Previously inspected tests are not blind, exact paper methodology is
partly unknown, statistical significance was not established, and local[2]
provides no empirical evidence of multi-node scalability.

## Download and export

In the workspace file browser, navigate to
`work/CO_PySpark_Project/stage5/` and use the file Download/export control for
`CO_PySpark_Project_Final.zip`, or download individual documents. The absolute
cloud-workspace path is `/workspace/work/CO_PySpark_Project/stage5/`; this is not
automatically a folder on your laptop. If your client does not expose individual
file downloads, use its workspace export facility and retain the ZIP from this
folder. The agent cannot verify which download controls your client exposes.

Extract the ZIP on your laptop. Its top-level folder is `CO_PySpark_Project/`.
All 690 earlier evidence files are included; virtual environments, caches,
temporary Spark directories and redundant older project ZIPs are excluded.
The official raw dataset ZIP is included. No online publishing is required.
Compare the downloaded ZIP's SHA-256 with `PACKAGE_SHA256.txt`:

```bash
sha256sum CO_PySpark_Project_Final.zip
```

Windows PowerShell:

```powershell
Get-FileHash .\CO_PySpark_Project_Final.zip -Algorithm SHA256
```

## Recheck without retraining

From the extracted project root:

```bash
python stage5/verify_evidence.py
.venv-stage3/bin/python -m stage5.demo --model random_G2
```

The verification script uses the standard library. See `Demo_Guide.md` for
creating the pinned Spark environment and Windows commands. Do not run the
complete Stage 3 test suite as a read-only check: one test refits random forest.

## Rebuild documents only

The saved documents are ready to open; no regeneration is needed for viewing.
Optional document builds use a separate environment:

```bash
python3.12 -m venv .venv-docs
.venv-docs/bin/python -m pip install -r stage5/requirements-docs.txt
.venv-docs/bin/python stage5/build_figures.py
.venv-docs/bin/python stage5/build_report.py
.venv-docs/bin/python stage5/build_slides.py
soffice --headless --convert-to pdf --outdir stage5 stage5/Final_Report.docx
soffice --headless --convert-to pdf --outdir stage5 stage5/Project_Presentation.pptx
.venv-docs/bin/python stage5/validate_deliverables.py
python stage5/package_project.py
```

PDFs were produced with LibreOfficeDev 26.8.0 in the execution environment.
Font substitution or another Office version can change pagination; the document
check records the delivered layout. Edit identity placeholders in DOCX/PPTX and
export fresh PDFs before submission. Regeneration from scripts replaces Stage 5
documents, so preserve manual edits separately. Package generation refuses to
replace an existing final ZIP; use a fresh output filename for a revised edition.

`FILE_INVENTORY.csv` covers all package members except itself. The ZIP does not
contain itself or its external checksum/packaging status files. Exact archive
integrity and preservation checks are recorded in `evidence/package_validation.json`.

The next step is student/supervisor review: fill identity placeholders, review
scientific caveats and match institutional formatting requirements. No further
experiment or submission is authorized by this package.
