# Evaluation

## Metrics

The primary metric is exact binary answer accuracy. Responses are normalized to `yes`, `no`, or `incomprehensible`; only the correct `yes`/`no` answer counts as correct.

The evaluation also reports accuracy by query type (`basic`, `conditional`, `joint`, `nested`) and by causal-graph size (`5` through `9` variables). `min_type_accuracy` and `min_difficulty_accuracy` measure worst-slice performance. `coverage_percent` records how much of the 1,000-example alpha benchmark was answered, and `valid_answer_percent` records how often outputs normalize to explicit `yes` or `no` answers.

## Baselines and Targets

The released benchmark is balanced, so random guessing is expected to score about 50% accuracy. The paper reports GPT-4o mini at 50.0% with standard prompting, 61.7% with CausalCoT, 47.5% with a solver baseline, and 80.6% for the paper's best GPT-4o mini configuration.

## Evaluation Protocol

Methods write JSONL prediction artifacts with `question_id` and either `prediction` or `response`. Optional metadata such as `type` and `difficulty` may be included for inspection, but scoring uses the benchmark file as ground truth and treats missing question IDs as incorrect. `scripts/evaluate.sh` reads prediction artifacts and writes `scoring/scores.json`. The evaluator does not import from `method/` or rerun the method.
