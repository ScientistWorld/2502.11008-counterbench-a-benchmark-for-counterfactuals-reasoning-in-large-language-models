# Evaluation

## Protocol

Every method registered as `scripts/methods/<name>.sh` is run by the evaluator on a question file, and its answers are scored against gold answers that the evaluator derives itself. Nothing a method writes is trusted except its yes/no answers.

| slice | command | questions | output |
|---|---|---|---|
| train (visible, labeled) | `bash scripts/evaluate_train.sh [names...]` | 416 generated questions, public wording | `scoring/scores_train.json` |
| paper's data (visible, labeled) | `bash scripts/evaluate.sh [names...]` | the 1,000 CounterBench alpha questions | `scoring/scores.json` (not ranked) |
| hidden test (ranked) | `bash scripts/evaluate_test.sh` (no arguments, run by the gym) | 832 held-out questions, unseen wording and names | `scoring/scores_test.json` |

Rules of the hidden test:
- Every registered method starts with the worst value (0.0) on every metric. It keeps that value if it fails or never finishes.
- A run fails if it exits non-zero, writes no output file, or writes an impossible row: not a JSON object, an unknown or duplicate `question_id`, or a non-string `answer`.
- An answer string other than `yes`/`no` (case and trailing punctuation are ignored) is wrong, and so is a missing question.
- The method gets only `question_id`, `given_info` and `question`. While it runs, the hidden questions' gold data is not readable.
- There is no time limit. LLM methods need one GPU.

## Experiments and Metrics

All metrics are exact-answer accuracies in percent (higher is better). The test is balanced, so guessing scores about 50.

| experiment (weight) | metrics |
|---|---|
| `counterfactual_by_type` (0.5) | `accuracy` overall; `basic_accuracy`, `conditional_accuracy`, `joint_accuracy`, `nested_accuracy`; constraint `min_type_accuracy` (worst family) |
| `counterfactual_by_size` (0.3) | `vars5_accuracy` ... `vars9_accuracy` (the paper's sizes), `vars10to12_accuracy` (larger than the paper's graphs); constraint `min_size_accuracy` (worst size bucket) |
| `rule_order` (0.2) | `causal_order_accuracy` (rules listed causes-first), `shuffled_order_accuracy` (rules in random order) |

The hidden test has 208 questions per family. Each size from 5 to 9 has 128 questions and the 10-12 bucket has 192. Each rule order has 416, and answers are balanced in every cell.

The rank combines each metric's improvement over the reference, weighted by the coefficients in `scoring/reference.json`. A method that gains overall accuracy by giving up one family or one size bucket is penalised through the `min_*` constraints.

## Baselines and Reference Points

On the hidden test, with the same local model (Qwen2.5-7B-Instruct, greedy):
- random guessing: about 50;
- standard prompting (asking for the answer directly): about 53.
The reproduced reference method's scores are in `scoring/scores_test.json`, with paper context in `scoring/reference.json`.

The paper reports, for GPT-4o mini on CounterBench alpha:
- standard prompting 50.0;
- CausalCoT 61.7;
- a solver/tool baseline 47.5;
- its proposed method 80.6.
Those are closed API models, so their numbers are not on this gym's scale. They are kept under `_paper_` keys.
