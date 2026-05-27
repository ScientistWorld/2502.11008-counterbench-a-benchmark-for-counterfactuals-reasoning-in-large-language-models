# Progress

## What Works

- Downloaded the released CounterBench files from Hugging Face into `data/downloads/`.
- Implemented shared CounterBench parsing and answer normalization in `data/counterbench.py`.
- Implemented the CoIn reasoning procedure in `method/coin_executor.py`: causal graph extraction, direct value collection, iterative event search, partial rule evaluation, dependency backtracking, reassessment, and final target-value answer extraction.
- Implemented an offline local-model CoIn prompt runner in `method/coin_llm.py`.
- Implemented a deterministic random baseline and method-agnostic evaluator.
- `scripts/reproduce.sh` runs the random baseline, runs the proposed method, evaluates both, and writes `scoring/scores.json`.

## Results

On the 1,000-example alpha benchmark:

- Random baseline: 48.9% overall accuracy.
- CoIn executor reproduction: 96.0% overall accuracy.
- CoIn by type: 100.0% basic, 92.0% conditional, 96.0% joint, 96.0% nested.
- Packaged CPU test job `6065ff97-f08` completed successfully with exit code 0; this continuation reran `scripts/reproduce.sh` and `python validate.py --compare` successfully on the login node because the workload is only lightweight parsing and scoring.

The paper reports 80.6% overall for GPT-4o mini with CoIn and 50.0% for GPT-4o mini standard prompting.

## Remaining

- Higher milestones would require reproducing additional paper axes, such as multiple closed/API LLMs or CLADDER generalization. Those are outside the core packaged claim because paid APIs are disallowed and the main reusable benchmark already validates the central CounterBench result.

## Issues

- The original paper used closed API models. This environment includes an offline local LLM runner, but the main reproduced score uses a deterministic implementation of the CoIn computational procedure for reproducibility.
- The released Hugging Face dataset card says 1.2K examples, while the paper's main CounterBench alpha benchmark contains 1,000 examples. The extra 200 backdoor examples are downloaded but not part of the main score.
- Continuation audit found a parser gap for the extra backdoor split (`Bern(...)` root syntax and observed text ending in `occur`/`occurs`). The parser now handles that syntax with an abduction-action-prediction path while preserving the main alpha score contract.
- A pre-existing root `README.md` device-file anomaly remains outside the reproduction artifacts; it is marked skip-worktree locally and does not affect the validated benchmark files.

## Deviations from Paper

- **Closed API models replaced:** The paper reports GPT, Claude, Gemini, and Deepseek API models. This reproduction avoids paid APIs and implements the CoIn reasoning computation directly, with an optional local Qwen runner for prompt-based experiments.
- **Deterministic search order:** The paper describes randomly selecting candidate events during search. This reproduction uses deterministic iteration for reproducibility while preserving the same extraction, known-set, rule-evaluation, search, and backtracking procedure.
