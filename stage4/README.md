# Stage 4 — controlled optimization

This stage compares validation-selected GBT + Hour and Linear Regression + Hour
against their **own Stage 3 baselines**. The prepared dataset, 12 predictors,
outer train/test memberships, target scale and task are unchanged. No final
academic report or presentation is produced here.

The main entry points are `runs/controlled_v1/experiment_review.md`,
`candidate_results.csv`, `fold_results.csv`, `final_results.csv`,
`matched_comparison.csv` and the charts in that run directory. Results are actual
executed outputs, not expectations. The prior Stage 3 summary was checked before
running; see `step1_verification.json`.

## Reproduce

From the project root, reuse the isolated environment from Stage 3:

```bash
.venv-stage3/bin/python -m stage4.optimize --run-name controlled_rerun_01
STAGE4_TEST_RUN=controlled_rerun_01 .venv-stage3/bin/python -m unittest discover -s stage4/tests -v
python -m stage4.summarize --run-name controlled_rerun_01
```

`summarize` uses Matplotlib for scientific charts. It was executed with the host
Python, where Matplotlib is already installed; its exact plotting versions are
recorded in `plot_environment.json`. It does not use Spark or fit models. For
another machine, install the recorded plotting dependencies in a separate local
environment. Model dependencies remain the unchanged
`stage3/requirements-lock.txt`. No system installation is needed.

Run names must be new: the optimizer refuses to overwrite an existing run. The
default tests validate `controlled_v1`; set `STAGE4_TEST_RUN` for another full run.
On Windows substitute `.venv-stage3\Scripts\python.exe` and set the test variable
with PowerShell `$env:STAGE4_TEST_RUN="controlled_rerun_01"`.

All original Stage 2/3 files, including models and historical checksums, are
verified before and after optimization. Do not call earlier stage packaging or
audit scripts into the original directory, since those may replace historical
files. Use the Stage 4 packaging script for a separate archive.

## Frozen search protocol

Read `methodology.md` and `config.json`. Eight GBT configurations and six LR
configurations are specified before training. G0 and L0 are the unchanged Stage 3
controls. There are 14 configurations under each of two outer policies, with
42 validation fits and four selected final fits in total. No candidate is added,
removed or revised in response to validation or test scores.

For the random policy, only the 5,552 original training rows are ranked by
SHA-256 of `1042|source_row`. The first 4,441 become inner training and the final
1,111 become validation. For chronology, two expanding windows use 3,331/1,110
and 4,441/1,111 training/validation rows. All chronological validation timestamps
follow their training timestamps and precede the unchanged outer test period.
Validation row IDs are saved, not reconstructed from model outcomes.

Each candidate fits its complete Pipeline, including MinMaxScaler, independently
on each inner-training fold. Selection minimizes **pooled validation RMSE**
within each family and policy. Chronological validation predictions from the two
disjoint windows are pooled; fold R² values are not averaged. Ties within 1e-12
favor the earlier configured candidate, with the unchanged baseline first.

`selection_lock.json` records all four choices and hashes of the frozen protocol
and validation results before any Stage 4 test evaluation. Each winner is then
refitted on all 5,552 outer-training rows and evaluated on the same 1,389 test
rows used by its Stage 3 counterpart. No post-test reselection is allowed.

## Outputs and resource settings

- `prior_preservation.json`: hashes of the 428 pre-existing project artifacts.
- `config.json`: candidate configurations, reasons, selection policy and scope.
- `runs/<name>/frozen_config.json`, `optimize_source.py`: exact run inputs/source.
- `validation_memberships.csv`: every inner-fold training/validation row ID.
- `candidate_results.*`: pooled validation metrics and candidate runtime.
- `fold_results.csv`: fold metrics, training counts, fit time and configurations.
- `validation_<policy>_<candidate>/`: held-out validation predictions, learned
  scaler extrema and effective fitted parameters for every fold.
- `selection_lock.json`: validation-only selection before test evaluation.
- `final_<policy>_<candidate>/`: final predictions, fitted PipelineModel,
  scaler extrema and effective model parameters.
- `final_results.*`, `matched_comparison.csv`: validation/test metrics, Stage 3
  counterparts, absolute/percentage changes, gaps and runtime.
- `events.jsonl`, execution/test logs, `environment.json`, `completion.json`:
  actual run evidence and software/resource details.
- `test_stage4.log` and `verification_summary.json`: automated validation.

The existing Spark 4.0.1 session settings are reused: `local[2]`, a 2 GiB JVM heap,
four shuffle partitions, two input partitions and sequential fits. Fold data is
cached and released. No parallel model grid or multiple concurrent Spark sessions
are started. Total process memory includes overhead beyond the configured heap.
Candidate runtime includes fitting, validation evaluation and artifact writes;
search runtime sums candidate times. Final runtime includes refitting, test
evaluation and model serialization. Neither is a cluster speedup benchmark.

Stage 3 test results had already been inspected. These matched comparisons are
therefore **not completely blind**. The paper's uncertain settings prevent a
claim that it has been beaten, even if a score exceeds 0.921. No statistical
significance is claimed. Stop after this stage for review.
