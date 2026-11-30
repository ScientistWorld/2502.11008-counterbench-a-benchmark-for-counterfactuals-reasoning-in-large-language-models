# Evaluation Targets

Ranked slice: the hidden test (`bash scripts/evaluate_test.sh`, no arguments) → `scoring/scores_test.json`. The visible train slice (`bash scripts/evaluate_train.sh`) has the same experiments and metrics → `scoring/scores_train.json`. Reference values (method `coin`) and the coefficients are in `scoring/reference.json`.

## Primary: counterfactual_by_type (weight 0.5)

- **Benefit**: `accuracy` (coefficient 1.0), plus `basic_accuracy`, `conditional_accuracy`, `joint_accuracy`, `nested_accuracy` (0.2 each).
- **Constraint**: `min_type_accuracy` (0.35), the worst query family.
- **Paper target** (GPT-4o mini, CounterBench alpha): 80.6 overall vs 50.0 for standard prompting. It is not on this gym's scale (closed model); it is kept under `_paper_coin_gpt4o_mini`.

## Secondary: counterfactual_by_size (weight 0.3)

- **Benefit**: `vars5_accuracy` ... `vars9_accuracy` (0.15 each) and `vars10to12_accuracy` (0.3; graphs larger than the paper's).
- **Constraint**: `min_size_accuracy` (0.35), the worst size bucket.
- **Paper trend**: accuracy falls with graph size (GPT-4o mini CoIn: 92.0 → 73.5 from 5 to 9 variables).

## Secondary: rule_order (weight 0.2)

- **Benefit**: `shuffled_order_accuracy` (1.0) and `causal_order_accuracy` (0.5).
- This slice is not in the paper. It checks that a method follows the causal structure rather than the listing order.

## Reference and Baselines on the Hidden Test

The reference is the paper's method on the local model; the baselines use the same model or none. Their numbers are filled from `scoring/scores_test.json`; see the table at the end of this file.

## Constraint Summary

- Every query family and every size bucket counts, through the `min_*` metrics.
- The language model is fixed (see `CONSTRAINTS.md`), so a gain must come from the reasoning procedure, not from model capacity.
- A failed run (crash, missing output, impossible rows) scores 0.0 on every metric.

## Hidden-Test Numbers (from `scoring/scores_test.json`)

| method | accuracy | basic | cond. | joint | nested | min_type | vars5 | vars6 | vars7 | vars8 | vars9 | vars10-12 | min_size | causal order | shuffled |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `coin` (reference) | 71.6 | 72.1 | 71.2 | 72.6 | 70.7 | 70.7 | 76.6 | 85.2 | 73.4 | 69.5 | 60.9 | 66.7 | 60.9 | 74.5 | 68.8 |
| `standard` | 53.5 | 52.9 | 52.4 | 52.4 | 56.2 | 52.4 | 59.4 | 50.8 | 53.1 | 54.7 | 50.0 | 53.1 | 50.0 | 54.1 | 52.9 |
| `random` | 50.6 | 47.6 | 55.8 | 52.4 | 46.6 | 46.6 | 49.2 | 53.9 | 55.5 | 43.8 | 50.0 | 51.0 | 43.8 | 47.4 | 53.8 |

- Noise: the bootstrap SD of the reference's accuracy is about 1.5 pp (n = 832).
- Greedy generation on a different GPU node changes the reference by about 1 pp: a run on another node scored 70.8.
- An honest improvement has to clear that noise.
