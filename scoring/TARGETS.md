# Evaluation Targets

## Primary: counterbench_by_type

Tests whether a system answers deterministic counterfactual questions across all major query categories.

- **Metric**: `accuracy` (higher is better)
- **Constraint metric**: `coverage_percent` (higher is better; systems should answer the full benchmark)
- **How to run**: generate prediction JSONL files and run `bash scripts/evaluate.sh <predictions.jsonl>`.

## Primary: counterbench_by_difficulty

Tests whether the system remains effective as the number of causal variables increases.

- **Metric**: per-difficulty accuracy from `vars5_accuracy` through `vars9_accuracy` (higher is better)
- **Constraint metric**: `coverage_percent` (higher is better)
- **How to run**: generate prediction JSONL files with difficulty metadata and run `bash scripts/evaluate.sh <predictions.jsonl>`.
