# Scientist Constraints

## Data

Use the provided CounterBench alpha dataset file `data_balanced_alpha_V1.json` for the main benchmark. Do not add new labeled counterfactual questions to the evaluation set or train on the benchmark labels.

## Evaluation

Submit prediction artifacts in the same JSONL format and score them with `scripts/evaluate.sh`. The evaluator must remain method-agnostic and must not import from `method/`.

## Model Resources

If using an LLM, use an offline local/open model available through the workspace downloads or a similarly sized local model. Do not use paid or closed API calls. Improvements should come from reasoning procedure changes, not from switching to a much larger proprietary model.

## Compliance Checklist

- [ ] Evaluation uses `data/downloads/data_balanced_alpha_V1.json`
- [ ] No benchmark labels are used to tune answers
- [ ] Predictions are scored through `scripts/evaluate.sh`
- [ ] No paid or closed API model is used
- [ ] `eval/` does not import from `method/`
