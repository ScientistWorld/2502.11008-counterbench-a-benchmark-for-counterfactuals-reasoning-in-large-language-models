# Scientist Constraints

## Method Contract

- A method is a script `scripts/methods/<name>.sh <input.jsonl> <output.jsonl>`, run from the workspace root.
  - Input rows: `question_id`, `given_info`, `question`.
  - Output rows: `{"question_id", "answer": "yes" | "no"}`.
- The hidden test runs every registered method on questions it has never seen, with one GPU, no internet and no time limit. A method must therefore work offline from what is in the workspace (after `scripts/download.sh`).
- A crash, a missing output file or an impossible row (non-string answer, unknown or duplicate id) scores 0.0 on every metric.

## Model

- The only language model a method may use is the provided **Qwen2.5-7B-Instruct** (`data/downloads/Qwen2.5-7B-Instruct`), with its weights unchanged.
- No other or larger model, no paid or closed API, no fine-tuning or adapters.
- The reference and the baselines all use this model, so a gain must come from how the model is used: prompting, decoding, sampling and aggregation, multi-step pipelines, verification, or handing a formal representation the model wrote to an exact program.

## Data

- Do not read, copy or regenerate anything under `eval/test/`, or any file derived from it, from inside a method. The hidden test removes that data from disk while methods run.
- The train slice (`eval/train/train_set.json`) and the CounterBench alpha set (`data/downloads/`) may be used for development, demonstrations and checking. Do not tune to the hidden test. It is worded differently, so wording-specific tricks do not transfer.
- The natural-language reading of each scenario must go through the model. A hand-written grammar or regex parser for particular wordings is out of scope, and it fails on the hidden wordings anyway.

## Evaluation

- Score with `scripts/evaluate_train.sh` (train) and `scripts/evaluate.sh` (paper's data). Do not edit `eval/` or the gold data.
- `eval/` never imports `method/`.

## Compliance Checklist

- [ ] Only the provided Qwen2.5-7B-Instruct weights, unchanged, are used
- [ ] No API or network access at run time
- [ ] The method reads nothing under `eval/test/`
- [ ] No hand-written parser of specific question wordings
- [ ] Answers are `yes` / `no` strings, one row per question
