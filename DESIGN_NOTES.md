# Train/Test Evaluation Design Notes

## Checks Performed

- Reviewed `scripts/evaluate_train.sh` and `scripts/evaluate_test.sh` side by side. The test wrapper calls `eval.test.evaluate` and writes `scoring/scores_test.json`; the train wrapper calls `eval.train.evaluate` and writes `scoring/scores_train.json`.
- Checked that both slices score prediction artifacts from `outputs/*/predictions.jsonl` or explicit paths rather than importing or rerunning `method/`.
- Checked for train/test cross-imports and forbidden paper-agreement metric names in the split evaluators and `scoring/reference.json`.
- Confirmed `scoring/scores_train.json` and `scoring/scores_test.json` are absent.
- Ran static validation only: `bash -n scripts/evaluate_train.sh`, `bash -n scripts/evaluate_test.sh`, and JSON parsing for `scoring/reference.json`.

## Changes Made

- Added `valid_answer_percent` to both train and test evaluators. This separates "a row exists" from "the row contains an explicit yes/no answer," so a future method cannot satisfy coverage while emitting unusable responses.
- Added `min_type_accuracy` to the type experiment. This rewards methods that improve all CounterBench query families and makes it harder to hide collapse on one family behind aggregate accuracy.
- Added `min_difficulty_accuracy` to the difficulty experiment. This catches methods that optimize only easy graph sizes while regressing on harder variable counts.
- Added a top-level `slice` marker to `scores_train.json` and `scores_test.json` outputs so artifacts are clearly distinguishable.
- Updated `scoring/reference.json` metric entries with the required `higher_is_better`, `coefficient`, and `description` fields, and added reference values for the new worst-stratum and valid-answer metrics.

## Runtime Concerns For Next Iteration

- The current split is a deterministic stratified half split over the released alpha dataset. If a future agent can see the full dataset and the train splitter, the complement IDs are inferable even if `eval/test/` is hidden. The new worst-stratum metrics improve shortcut detection, but a stronger future design would use a genuinely withheld data source or hidden perturbation generator.
- The split evaluators intentionally accept full-dataset prediction files and ignore rows outside the active slice. This matches existing method artifacts, but it means extra predictions are not penalized.
- `valid_answer_percent` may saturate for most reasonable methods because any parseable yes/no counts as valid. Its purpose is a format/coverage constraint, not a benefit metric.
- The paper markdown path provided in the prompt was not present in this environment, so this pass used the existing workspace targets and reference schema for metric choices.
