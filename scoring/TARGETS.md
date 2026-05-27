# Evaluation Targets

## Primary: counterbench_by_type

Tests whether a system answers deterministic counterfactual questions across all major query categories.

- **Metrics**: `accuracy`, `basic_accuracy`, `conditional_accuracy`, `joint_accuracy`, and `nested_accuracy` (higher is better)
- **Balance metric**: `min_type_accuracy` (higher is better; systems should not solve only one query family)
- **Constraint metrics**: `coverage_percent` and `valid_answer_percent` (higher is better; systems should answer the full benchmark with explicit yes/no outputs)
- **How to run**: generate prediction JSONL files and run `bash scripts/evaluate.sh <predictions.jsonl>`.

## Primary: counterbench_by_difficulty

Tests whether the system remains effective as the number of causal variables increases.

- **Metrics**: per-difficulty accuracy from `vars5_accuracy` through `vars9_accuracy` (higher is better)
- **Balance metric**: `min_difficulty_accuracy` (higher is better; systems should not solve only the shortest graphs)
- **Constraint metrics**: `coverage_percent` and `valid_answer_percent` (higher is better)
- **How to run**: generate prediction JSONL files with difficulty metadata and run `bash scripts/evaluate.sh <predictions.jsonl>`.
