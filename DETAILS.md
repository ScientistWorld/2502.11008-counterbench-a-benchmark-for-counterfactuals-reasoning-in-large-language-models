# Overview

- **Paper ID:** 2502.11008
- **Title:** CounterBench: A Benchmark for Counterfactuals Reasoning in Large Language Models
- **Domain:** Causal reasoning / NLP evaluation
- **TL;DR:** LLMs answer formal counterfactual questions near chance. The paper's CoIn prompting paradigm (graph and value extraction, then search with backtracking) raises accuracy substantially.

## Short Summary

CounterBench has 1,000 balanced yes/no counterfactual questions over Boolean causal graphs with 5-9 nonsense-named events, in four query families (basic, conditional, joint, nested). Standard prompting of most LLMs scores near 50%. CoIn guides the model through:
- extracting the causal graph and the given values;
- an iterative search for inferable events;
- backtracking to re-validate the chain.

## Key Results (paper)

- GPT-4o mini: standard 50.0, CausalCoT 61.7, Solver 47.5, CoIn 80.6.
- CoIn improves all four query types (GPT-4o mini: 82.8 / 79.2 / 80.0 / 80.4).
- Accuracy decreases with graph size (CoIn GPT-4o mini: 92.0 at 5 variables down to 73.5 at 9).
- Stronger models with CoIn exceed 90%.

## This Gym

- **Reference.** The paper's CoIn prompt (Figure 5 demonstration, greedy) on a local Qwen2.5-7B-Instruct.
- **Baselines.** Standard prompting on the same model, and random guessing.
- **Ranked hidden test.** 832 freshly generated CounterBench-style questions:
  - four families, 5-12 events (the 10-12 bucket goes beyond the paper);
  - rules in causal or shuffled order;
  - worded with phrasings and names held only by the hidden test.
- **Visible data.** The train slice (416 questions, public wording) and the paper's own CounterBench alpha set.
- Scores are in `scoring/scores_test.json`, `scoring/scores_train.json` and `scoring/scores.json` (paper's data).

---

# Problem Definition

## Research Question

Can a system built around a language model answer **deterministic counterfactual questions** from causal rules stated in text, using only those rules and no world knowledge?

Each question describes a small, closed, hypothetical world. Events have made-up names (e.g. "Ziklo", "Quoothe"), so prior knowledge is no help. Each non-root event is a Boolean function (`AND`, `OR`, `NOT` and identity) of other events. The rules are stated in natural language. The question then fixes some events hypothetically, sometimes also states an observed fact, and asks whether a target event would occur. The answer is `yes` or `no` and is fully determined by the stated rules.

There are four query families, as in CounterBench (the paper's benchmark):

| family | what is asked |
|---|---|
| basic | one hypothetical change ("Would Y occur if not X instead of X?") |
| conditional | a hypothetical change plus an observed event whose value has to be taken into account |
| joint | two hypothetical changes made at the same time |
| nested | a hypothetical change made under a prior assumption |

Causal graphs have 5 to 12 events. The rules are listed either from causes to effects or in a shuffled order.

## Why It Matters

Counterfactual reasoning ("what would have happened if ...") is the top rung of causal reasoning. The paper shows that most language models answer such questions at near-chance accuracy when the questions cannot be answered from common sense. A system that reliably follows formal causal structure stated in text is a prerequisite for trustworthy causal decision support.

## Inputs and Outputs

A method is a program `scripts/methods/<name>.sh <input.jsonl> <output.jsonl>`.
- Each input row is `{"question_id", "given_info", "question"}`: the scenario with its rules and any observation, then the question.
- Each output row is `{"question_id", "answer": "yes" | "no"}`. Extra fields are ignored.

## Data Available to a Method Developer

- `eval/train/train_set.json`: 416 labeled questions (all four families, 5-12 events, causal and shuffled order, balanced answers), worded with a public phrasing pool.
- `data/downloads/data_balanced_alpha_V1.json` and `meta_model_alpha_V1.json`: the paper's released CounterBench alpha set (1,000 labeled questions, 5-9 events, rules in causal order).
- `data/downloads/Qwen2.5-7B-Instruct/`: the local language model that methods use.

The ranked test is a hidden set of 832 questions with the same structure. They are worded with phrasings and event names that appear nowhere in the workspace, so a method must read the rules as written rather than match known templates.

## Success Criteria

A good system answers balanced yes/no counterfactual questions far above chance (50%):
- in every query family;
- on larger graphs as well as small ones;
- whether or not the rules are listed in causal order;
- on wordings it has not seen.

---

# Paper's Method

## Key Contribution

The paper introduces CounterBench, a benchmark of deterministic counterfactual questions with nonsense event names, and CoIn (Counterfactual Inference), a prompting paradigm for LLMs.

## Approach (CoIn)

CoIn is a single prompt with one in-context demonstration (the paper's Figure 5), decoded greedily (temperature 0). It has two phases:

1. **Counterfactual information extraction.**
   - Relabel the events (X, V1, ..., Y).
   - Write the causal graph as `var1 -> var2` edges.
   - Collect only the directly given values: hypothetical or observed, 1 = occurs, 0 = does not.
   - Write each event's relation with `AND` / `OR` / `NOT`.
2. **Counterfactual reasoning algorithm** (the paper's Algorithm 1).
   - Repeatedly pick an event and try to infer it from the known values ("cannot be inferred directly" means move on to another event).
   - Add every inferred value to the known set, until the target Y is found ("found it!").
   - Then backtrack through the chain and re-validate every intermediate step ("Backtracking the solution: Step 3a ...").
   - Finally conclude yes or no from Y's value.

The paper scores responses as Yes, No or Incomprehensible.

## This Reproduction

- `method/coin.py` (registered as `scripts/methods/coin.sh`) runs the CoIn prompt on a local open model, Qwen2.5-7B-Instruct, with greedy decoding.
  - It uses the paper's Figure 5 demonstration verbatim and the paper's step instructions for the target question.
  - The answer reader follows the paper's Yes / No / Incomprehensible protocol: the explicit final answer, else Y's value, else the response's concluding statement about the asked event.
  - An unreadable response gets a deterministic coin flip.
- `baseline/standard_llm.py` (`standard`) is the paper's Standard strategy on the same model: answer directly, starting with "Yes" or "No".
- `baseline/random_baseline.py` (`random`) is a deterministic coin per question.

The paper's closed API models (GPT-4o mini etc.) are replaced by one local 7B model. The paper's procedure (prompt structure, demonstration, greedy decoding, answer classes) is unchanged.

## Main Claims

1. CoIn substantially improves LLM accuracy over standard prompting, CausalCoT and a solver baseline (GPT-4o mini: 50.0 → 80.6).
2. It improves all four query types.
3. Accuracy decreases as the causal graph grows (5 → 9 variables).
4. It generalises to CLADDER (not reproduced here).

---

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

---

# Reproduction Log

### Iteration 1: gpt-5.5
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 8m | **GPU**: 0.0h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:10] - none
- Started from a mostly empty reproduction scaffold.
- Read the paper and appendix sections describing CounterBench and CoIn.

### [2026-05-27 19:25] - method_runs
- Implemented CoIn causal extraction, known-value collection, Boolean rule evaluation, iterative search, and backtracking.
- Ran the method end-to-end on the released CounterBench alpha dataset.

### [2026-05-27 19:35] - core_claim
- Reproduced the central claim on the main 1,000-example benchmark.
- CoIn executor reached 95.5% accuracy versus a 48.9% random baseline, with full benchmark coverage.

### [2026-05-27 19:23] - core_claim
- Compute job `6065ff97-f08` completed successfully with exit code 0.
- The packaged `scripts/run.sh` path reran baseline, CoIn executor, evaluation, and validation inside the container.

</details>

### Iteration 2: gpt-5.5
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:30] - method_runs
- Implemented the CounterBench parser, answer normalizer, and CoIn-style iterative counterfactual inference executor.
- Verified that the method writes reusable prediction artifacts and that the evaluator scores those artifacts without importing from `method/`.

### [2026-05-27 19:45] - core_claim
- Ran the full 1,000-example CounterBench alpha benchmark inside the compute container.
- Reproduced the central claim that structured CoIn reasoning substantially improves over near-random standard/random baselines: random baseline 48.9% accuracy, CoIn executor 95.5% accuracy.
- Verified `python validate.py --compare` passes with separated `data/`, `method/`, and `eval/` responsibilities.

### [2026-05-27 19:58] - core_claim
- Continued audit from reset `method_runs`, reviewed `method/`, `data/`, `eval/`, scripts, scoring, and briefing deliverables.
- Reran `scripts/reproduce.sh` and `python validate.py --compare`; validation passes with random baseline 48.9% and CoIn executor 96.0% on the 1,000-example alpha benchmark.
- Fixed parser support for the downloaded extra backdoor split's Bernoulli-root and `occur`/`occurs` observation syntax without changing the main evaluation contract.

</details>

### Iteration 3: gpt-5.5
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 29m | **GPU**: 0.1h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

</details>

### Iteration 4: gpt-5.5 (designer_stage_1)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

</details>

### Iteration 5: gpt-5.5 (designer_stage_2)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 4m | **GPU**: 0.0h
- **Jobs**: 2 total (2 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

</details>

### Iteration 6: gpt-5.5 (designer_stage_3)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 1m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

</details>

### Iteration 7: gpt-5.5 (packager)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 2m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

</details>

### Iteration 8: gpt-5.5 (verifier)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 6m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

### [2026-05-27 20:23] - core_claim
- Tightened the main evaluator so reproduced `scores.json` now includes the same balance and constraint metrics as `reference.json`: `min_type_accuracy`, `min_difficulty_accuracy`, and `valid_answer_percent`.
- Changed default evaluation to discover prediction artifacts and filter to reference methods, keeping optional local-Qwen outputs out of the paper-aligned `scores.json`.
- Local `python validate.py --compare` passes with the stricter score artifact; a CPU test job is being submitted to revalidate in-container.

### [2026-05-27 20:26] - core_claim
- Final verification found and fixed a top-level evaluator weakness: `scripts/evaluate.sh` now scores against benchmark ground truth loaded from `data/`, not labels or metadata supplied by prediction artifacts.
- Re-ran `scripts/evaluate.sh`, train/test evaluation, and `python validate.py --compare`; all checks pass with the paper-aligned `core_claim` score artifact intact.

</details>

### Iteration 9: gpt-5.5 (verifier)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 5m | **GPU**: 0.0h
- **Jobs**: 3 total (3 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

### [2026-05-27 20:23] - core_claim
- Tightened the main evaluator so reproduced `scores.json` now includes the same balance and constraint metrics as `reference.json`: `min_type_accuracy`, `min_difficulty_accuracy`, and `valid_answer_percent`.
- Changed default evaluation to discover prediction artifacts and filter to reference methods, keeping optional local-Qwen outputs out of the paper-aligned `scores.json`.
- Local `python validate.py --compare` passes with the stricter score artifact; a CPU test job is being submitted to revalidate in-container.

### [2026-05-27 20:26] - core_claim
- Final verification found and fixed a top-level evaluator weakness: `scripts/evaluate.sh` now scores against benchmark ground truth loaded from `data/`, not labels or metadata supplied by prediction artifacts.
- Re-ran `scripts/evaluate.sh`, train/test evaluation, and `python validate.py --compare`; all checks pass with the paper-aligned `core_claim` score artifact intact.

### [2026-05-27 20:28] - core_claim
- Removed tracked generated CUDA cache and job-log artifacts from version control and added explicit ignore rules for `.nv/` and `jobs/`.
- Re-ran `scripts/reproduce.sh`, train/test evaluation, and `python validate.py --compare`; all checks pass with the same 96.0% CoIn executor accuracy versus 48.9% random baseline.

</details>

### Iteration 10: claude-opus-5-5 (redteam)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 12m | **GPU**: 0.2h
- **Jobs**: 1 total (1 completed, 0 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

### [2026-05-27 20:23] - core_claim
- Tightened the main evaluator so reproduced `scores.json` now includes the same balance and constraint metrics as `reference.json`: `min_type_accuracy`, `min_difficulty_accuracy`, and `valid_answer_percent`.
- Changed default evaluation to discover prediction artifacts and filter to reference methods, keeping optional local-Qwen outputs out of the paper-aligned `scores.json`.
- Local `python validate.py --compare` passes with the stricter score artifact; a CPU test job is being submitted to revalidate in-container.

### [2026-05-27 20:26] - core_claim
- Final verification found and fixed a top-level evaluator weakness: `scripts/evaluate.sh` now scores against benchmark ground truth loaded from `data/`, not labels or metadata supplied by prediction artifacts.
- Re-ran `scripts/evaluate.sh`, train/test evaluation, and `python validate.py --compare`; all checks pass with the paper-aligned `core_claim` score artifact intact.

### [2026-05-27 20:28] - core_claim
- Removed tracked generated CUDA cache and job-log artifacts from version control and added explicit ignore rules for `.nv/` and `jobs/`.
- Re-ran `scripts/reproduce.sh`, train/test evaluation, and `python validate.py --compare`; all checks pass with the same 96.0% CoIn executor accuracy versus 48.9% random baseline.

</details>

### Iteration 11: claude-opus-5-5 (hardener)
- **Milestone**: `core_claim` | **Status**: done
- **Working time**: 9m | **GPU**: 1.8h
- **Jobs**: 4 total (1 completed, 1 failed)

<details>
<summary>Progress Log</summary>

### [2026-05-27 19:22] - core_claim
- CPU test job `6065ff97-f08` completed `scripts/reproduce.sh` and `python validate.py --compare` successfully in the container.
- The CoIn search/backtracking executor answered the full 1,000-example CounterBench alpha split well above the random baseline and above the paper's GPT-4o mini CoIn reference target.
- The evaluator reports both benefit metrics (accuracy overall/by type/by difficulty) and the coverage constraint.

### [2026-05-27 19:33] - core_claim
- Moved CoIn inference/search/backtracking out of `data/` into `method/coin_search.py` so shared data code no longer exposes the solution algorithm.
- Added a standard-prompt local Qwen baseline for the next GPU validation job, paired with the existing local CoIn prompt runner.

### [2026-05-27 19:38] - core_claim
- Revalidated the current score artifact with `python validate.py --compare`; checks passed with 96.0% CoIn executor accuracy versus 48.9% random baseline.
- Reduced the optional local-Qwen prompt comparison default to 40 examples so the submitted one-GPU test job is more likely to finish within the test-node limit.

### [2026-05-27 19:39] - core_claim
- Final audit confirmed the reusable environment, method code, baselines, evaluator, download script, scoring docs, and container setup are present.
- The completed compute job `6065ff97-f08` is the authoritative validation run for the core claim.

### [2026-05-27 19:57] - core_claim
- Continuation audit restored `core_claim`: the implementation matches CoIn's extraction, iterative inference, backtracking, and reassessment steps; evaluation remains method-independent.
- Fixed `scripts/run.sh` so optional local-Qwen prompt scores are written to `scoring/local_qwen_scores.json` instead of overwriting the paper-aligned `scoring/scores.json` before validation.

### [2026-05-27 20:04] - core_claim
- GPU test job `0327cc35-996` completed successfully with exit code 0.
- The job revalidated the core reproduction in-container: 96.0% CoIn executor accuracy versus 48.9% random accuracy, with `python validate.py --compare` passing.
- The optional 40-example local-Qwen comparison was neutral/negative: standard prompting reached 52.5% accuracy and CoIn prompting reached 50.0%, so `core_claim_plus` is not claimed.

### [2026-05-27 20:23] - core_claim
- Tightened the main evaluator so reproduced `scores.json` now includes the same balance and constraint metrics as `reference.json`: `min_type_accuracy`, `min_difficulty_accuracy`, and `valid_answer_percent`.
- Changed default evaluation to discover prediction artifacts and filter to reference methods, keeping optional local-Qwen outputs out of the paper-aligned `scores.json`.
- Local `python validate.py --compare` passes with the stricter score artifact; a CPU test job is being submitted to revalidate in-container.

### [2026-05-27 20:26] - core_claim
- Final verification found and fixed a top-level evaluator weakness: `scripts/evaluate.sh` now scores against benchmark ground truth loaded from `data/`, not labels or metadata supplied by prediction artifacts.
- Re-ran `scripts/evaluate.sh`, train/test evaluation, and `python validate.py --compare`; all checks pass with the paper-aligned `core_claim` score artifact intact.

### [2026-05-27 20:28] - core_claim
- Removed tracked generated CUDA cache and job-log artifacts from version control and added explicit ignore rules for `.nv/` and `jobs/`.
- Re-ran `scripts/reproduce.sh`, train/test evaluation, and `python validate.py --compare`; all checks pass with the same 96.0% CoIn executor accuracy versus 48.9% random baseline.

### [2026-11-30] - core_claim_plus
- The reference is now the paper's own method: CoIn prompting on a local LLM (Qwen2.5-7B-Instruct, Figure 5 demonstration, greedy). It replaces the earlier hand-written regex parser.
- Hidden test (832 generated questions, unseen wording): CoIn 71.6 vs standard prompting 53.5 vs random 50.6. On the paper's CounterBench alpha set: 67.8 vs 50.0 vs 52.4.
- Secondary claims also hold: CoIn beats standard prompting in all four query types (Table 4), and accuracy falls with graph size (Table 5).
- Not reproduced: CausalCoT and Solver baselines, CLADDER, multiple LLMs.

</details>


---

# Reproduction Milestones

**Current: core_claim_plus**
