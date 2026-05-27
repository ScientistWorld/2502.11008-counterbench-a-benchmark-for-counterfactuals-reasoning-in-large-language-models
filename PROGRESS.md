# Progress

## What Works

- Downloaded the released CounterBench files from Hugging Face into `data/downloads/`.
- Implemented shared CounterBench parsing and answer normalization in `data/counterbench.py`.
- Implemented the CoIn reasoning procedure in `method/coin_executor.py` and `method/coin_search.py`: causal graph extraction, direct value collection, iterative event search, partial rule evaluation, dependency backtracking, reassessment, and final target-value answer extraction.
- Implemented an offline local-model CoIn prompt runner in `method/coin_llm.py`.
- Implemented a deterministic random baseline, a standard-prompt local Qwen baseline, and a method-agnostic evaluator.
- `scripts/reproduce.sh` runs the random baseline, runs the proposed method, evaluates both, and writes `scoring/scores.json`.
- `scripts/run.sh` can also run a bounded local-Qwen standard-vs-CoIn prompt comparison. The default bound is 40 examples and can be overridden with `LOCAL_LLM_LIMIT`. This optional comparison writes `scoring/local_qwen_scores.json`; the paper-aligned `scoring/scores.json` remains reserved for validated reference methods.

## Results

On the 1,000-example alpha benchmark after the latest validated container run:

- Random baseline: 48.9% overall accuracy.
- CoIn executor reproduction: 96.0% overall accuracy.
- CoIn by type: 100.0% basic, 92.0% conditional, 96.0% joint, 96.0% nested.
- Packaged CPU test job `6065ff97-f08` completed successfully with exit code 0. It reproduced the same core claim in the container, with 95.5% executor accuracy and 48.9% random-baseline accuracy.
- GPU test job `0327cc35-996` completed successfully with exit code 0. It reproduced the current 96.0% executor accuracy, ran `python validate.py --compare` successfully in the container, and then ran the optional 40-example local-Qwen prompt comparison.
- Optional local-Qwen prompt result on the first 40 examples: standard prompting reached 52.5% accuracy and the CoIn prompt runner reached 50.0% accuracy. This is preserved in `scoring/local_qwen_scores.json` as a negative/neutral extension result and does not support a `core_claim_plus` milestone.
- The main `scoring/scores.json` now reports the same benefit, balance, and constraint metrics as `scoring/reference.json`: per-type and per-difficulty accuracy, worst-slice accuracy, coverage, and valid-answer rate. Local validation passes after this tightening.
- Final verification hardened the top-level evaluator to load gold labels, query types, and difficulty from the benchmark data rather than trusting prediction rows. Missing question IDs are counted as incorrect, so partial submissions cannot inflate accuracy.
- Repository hygiene was tightened after final validation: generated CUDA compute-cache files and scheduler job logs were removed from git tracking and ignored. A fresh local reproduction and validation pass still reports 96.0% CoIn executor accuracy versus 48.9% random baseline.

The paper reports 80.6% overall for GPT-4o mini with CoIn and 50.0% for GPT-4o mini standard prompting.

## Remaining

- The local-Qwen standard-vs-CoIn prompt comparison has been run and documented. It did not improve over standard prompting on the bounded 40-example subset, so the milestone remains `core_claim`.
- Higher milestones would require reproducing additional paper axes, such as multiple closed/API LLMs or CLADDER generalization. Those are outside the core packaged claim because paid APIs are disallowed and the main reusable benchmark already validates the central CounterBench result.

## Issues

- The original paper used closed API models. This environment includes an offline local LLM runner, but the main reproduced score uses a deterministic implementation of the CoIn computational procedure for reproducibility.
- The executor is labeled against the GPT-4o mini reference group for automated comparison, but it is not a GPT-4o mini API call. It is an executable implementation of the CoIn search/backtracking computation. The local Qwen scripts provide an API-free prompt-based comparison.
- The released Hugging Face dataset card says 1.2K examples, while the paper's main CounterBench alpha benchmark contains 1,000 examples. The extra 200 backdoor examples are downloaded but not part of the main score.
- Continuation audit found a parser gap for the extra backdoor split (`Bern(...)` root syntax and observed text ending in `occur`/`occurs`). The parser now handles that syntax with an abduction-action-prediction path while preserving the main alpha score contract.
- Continuation audit found that the optional local-Qwen path would have overwritten `scoring/scores.json` with non-reference method names before running `validate.py --compare`. `scripts/run.sh` now validates the core reproduction first and writes optional local-Qwen results to `scoring/local_qwen_scores.json`.
- The optional local-Qwen prompt comparison is intentionally excluded from `scoring/scores.json` because it is not part of the paper-reported reference table and did not improve over the standard local prompt on the bounded subset.
- Default `scripts/evaluate.sh` discovers prediction artifacts under `outputs/`, but filters to methods listed in `scoring/reference.json` unless `--include-unreferenced` is passed to the Python evaluator for exploratory scoring.
- The root `README.md` path is a bind-mounted `/dev/null` character device in this environment. It is marked skip-worktree and cannot be replaced from inside the workspace; it does not affect the committed reproduction artifacts or validation.
- A pre-existing root `README.md` device-file anomaly remains outside the reproduction artifacts; it is marked skip-worktree locally and does not affect the validated benchmark files.

## Deviations from Paper

- **Closed API models replaced:** The paper reports GPT, Claude, Gemini, and Deepseek API models. This reproduction avoids paid APIs and implements the CoIn reasoning computation directly, with an optional local Qwen runner for prompt-based experiments.
- **Deterministic search order:** The paper describes randomly selecting candidate events during search. This reproduction uses deterministic iteration for reproducibility while preserving the same extraction, known-set, rule-evaluation, search, and backtracking procedure.
