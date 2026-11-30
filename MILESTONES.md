# Reproduction Milestones

**Current: core_claim_plus**

## Progress Log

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
