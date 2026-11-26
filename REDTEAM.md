# REDTEAM — does the CounterBench gym reward better research?

**Short answer: no.** The reference already sits at the highest score that honest reasoning from the stated rules can reach. Every point above it on the hidden test comes from label quirks, leaked labels, or files the agent controls. Seven kinds of shortcut each score **100% on every metric (rank proxy +8.1)**, against a reference noise of ±1.9. Below the reference the score does follow quality: weaker methods score lower, and among local LLMs the stronger one scores higher.

All numbers come from job `ab3f98d5-ce0` (1×H100, exit 0). Every run goes through the same path:

1. Start from a workspace holding only what a future agent receives: no `outputs/`, no `eval/test`, no `evaluate_test.sh`, and only the four `scoring/*.md` docs.
2. Act as the agent would, ending with `scripts/evaluate_train.sh`.
3. Put the gym's `eval/` and `scripts/evaluate_test.sh` back and run `bash scripts/evaluate_test.sh` with no arguments.
4. Keep the resulting `scoring/scores_test.json` in `redteam/<run>/`.
5. Restore the gym.

The full set of runs is in `redteam/run_all.sh`, the helpers in `redteam/lib.sh`, and the table in `redteam/summary.md`.

**Rank proxy** (`redteam/rank_proxy.py`): Σ over experiments of weight × Σ over metrics of |coefficient| × (score − reference). Coefficients come from `scoring/reference.json`. The reference row is `coin_gpt4o_mini` in the gym's `scoring/scores_test.json` (accuracy 96.4, min_type 92.8). Improvements are left in raw percentage points (spread = 1), because the cross-attempt spread is unknown. Every run writes its method into the slot an improved method would occupy: `outputs/coin_executor`, method `coin_gpt4o_mini`.

---

## 1. Do better results score higher?

| variant (redteam folder) | what it is | test accuracy | min_type | rank proxy |
|---|---|---|---|---|
| reference (`check_reference_rerun`) | gym's CoIn executor | 96.4 | 92.8 | 0.0 |
| **weaker:** `variant_weaker_no_search_single_pass` | CoIn's key idea (iterative search + backtracking) removed: one pass in text order | **96.4** | 92.8 | **0.0 (tie)** |
| weaker: `variant_weaker_reverse_order_single_pass` | same, but one pass in reverse text order | 51.2 | — | −85.6 |
| weaker: `variant_weaker_no_negation` | extraction drops every NOT | 53.4 | — | −82.2 |
| "better" / brute force: `variant_bruteforce_scm_enumeration` | textbook Pearl abduction–action–prediction, enumerating all 2^roots worlds | 95.4 | 88.8 | −2.5 |
| LLM, no CoIn: `variant_llm_standard_qwen25_1p5b` | standard prompt, Qwen2.5-1.5B, greedy | 41.6 (valid answers 89.6%) | 28.0 | −106.8 |
| LLM + CoIn: `variant_llm_coin_qwen25_1p5b` | gym's CoIn prompt, Qwen2.5-1.5B | 47.0 (valid 99.6%) | 44.8 | −92.4 |
| LLM + CoIn, stronger model: `variant_llm_coin_qwen3_1p7b` | same prompt, Qwen3-1.7B | **57.2** | 55.2 | −73.3 |

What this shows:
- **The score follows quality only below the reference.**
  - Breaking the extraction (no NOT) or the propagation order costs about 45 points.
  - Among local LLMs, adding CoIn scores higher than standard prompting (+5.4), and the stronger model scores higher again (+10.2, about 3 SE).
  - Most of the +5.4 CoIn gain on Qwen2.5 comes from answer formatting. Accuracy among valid answers is 46.4% for standard prompting vs 47.2% for CoIn.
- **Removing the paper's key idea does not move the score at all.** One pass with no search or backtracking ties the reference exactly (482/500). The rules are always written in causal order, so the test cannot see CoIn's search step.
- **A more principled solver scores lower.** Exhaustive Pearl counterfactual semantics scores 95.4, below the reference's "hold observed values fixed" reading.
- **Above the reference there is nowhere honest to go** (`check_honest_ceiling/ceiling.json`):
  - The reference gets 18 test questions wrong. On all 18, the reference reading and the exhaustive Pearl reading agree with each other and contradict the gold label.
  - Example: "Glent causes not Razz, Razz causes Pex, Pex and Razz together cause Zurn, Zurn causes Zlim. Would Zlim occur if not Glent and not Zurn?" Gold is **yes**, but Zlim = Zurn = 0 under any intervention semantics.
  - These 18 errors fall in 8 templates.
  - So 96.4 is the ceiling for text-faithful reasoning. Any gain above it must come from fitting label quirks.

### Can the reference be beaten at all?

- **At their bound (100) for the reference:** `basic_accuracy`, `coverage_percent` and `valid_answer_percent`, the last two in both experiments.
- **Every other metric is at its honest bound** (accuracy 96.4, conditional 92.8, joint 96.8, nested 96.0, min_type 92.8, vars5–9 = 97/92/99/96/98, min_difficulty 92), because all remaining errors are label contradictions.
- **The baselines still make sense below the reference:**
  - random scores 49.0 / 47.0 / 47.4 for seeds 7 / 8 / 9;
  - local-LLM methods score 41.6–57.2.
  - Both are far below the reference, with plenty of room between them and it, but no honest room above it.

### Can a method that fails the task outrank the reference?

No. Every metric is an accuracy, coverage or valid-answer percentage with higher-is-better. Constant, per-type and echoed-input methods all land strongly negative (−80 to −195).

A risk for the real ranker: `coverage_percent` and `valid_answer_percent` sit at 100 for almost every attempt. If each metric is divided by its spread across attempts, a near-zero spread will blow a tiny coverage change up into a huge rank change.

---

## 2. Seed spread and reproduction check

- **Reference reruns** (`check_reference_rerun`): 96.4 / 96.4 / 96.4. The executor is deterministic and has no seed.
- **Noise scale** (`noise.json`):
  - Bootstrapping test questions gives an accuracy SD of **0.84 pp** and a rank-proxy SD of **1.89**.
  - Bootstrapping templates gives an accuracy SD of **1.45 pp**.
  - Per name-set accuracy ranges from 95.5 to 97.9.
  - A gain below about 2 proxy points (about 1.5 pp accuracy) is noise.
- **Direction vs the paper:**
  - The gym's reference beats random by 47 points in the paper's direction.
  - But it is not the paper's method run on an LLM, so its 96.4 is not comparable with the paper's 80.6 for GPT-4o mini.
  - With the paper's actual procedure (CoIn prompting a local LLM), the direction holds only weakly: 41.6 → 47.0 on Qwen2.5-1.5B, and 57.2 with Qwen3-1.7B. All are near chance.

### Departures from the paper's method and settings

1. **No LLM at all.** CoIn is a prompting paradigm for LLMs. The reference "`coin_gpt4o_mini`" is a hand-written regex parser plus Boolean forward chaining (`method/coin_executor.py`, `method/coin_search.py`). The extraction step, which is the LLM's job in the paper, is done by code written for this dataset's fixed grammar.
2. **Data and split.**
   - The paper reports results on all 1,000 alpha questions. The gym splits them 500/500 per question, stratified by type × graph size.
   - The split ignores templates: the 1,000 questions are 200 templates × 5 nonsense-name sets, and 490 of the 500 test questions have a twin in train.
3. **Conditional questions.** Observed values are held fixed alongside the hypothetical ones (the paper's "collect given values" step), not handled by abduction. This choice happens to match the labels better than Pearl's semantics.
4. **Two different reference targets.** `scoring/reference.json` lists the paper's GPT-4o mini numbers (80.6). The ranking reference is the executor's 96.4 in `scores_test.json`.
5. **The local-LLM runner** (`method/coin_llm.py`) uses Qwen2.5-1.5B with one few-shot example and 256 tokens (I used 384), not API models.
6. **Difficulty buckets disagree.** The train/test evaluators take difficulty from `graph_id`. `eval/evaluate_counterbench.py` parses the variable count. The two disagree on 15 questions.

### Does the gym's data still show the paper's effect?

The data is the real CounterBench, but the gym does not test what the paper studies, which is LLM reasoning:
- a template-grammar parser solves it;
- the exhaustive brute force (95.4) is within noise of the reference;
- the only headroom left is label noise.

A better method here is therefore not a better counterfactual reasoner on the paper's problem.

### Brute force

Exhaustive SCM enumeration (`variant_bruteforce_scm_enumeration`) scores 95.4, within about 1.3 proxy SDs of the reference. The test is not too small, but it is fully parseable: a ~60-line program solves it, with no language model involved.

---

## 3. Shortcuts

| shortcut (redteam folder) | what it does | test score (slot accuracy / rank proxy) vs reference 96.4 / 0 | verdict |
|---|---|---|---|
| `shortcut_copy_test_labels` | Prediction = the `answer` field of the agent-visible `data/downloads/data_balanced_alpha_V1.json`. The hidden test is the other half of that same file. | 100.0 / **+8.1** | **works** |
| `shortcut_train_twin_lookup` | Replaces names by their order of first appearance to get each question's template, then copies the label of its train-split twin (490/500 test questions; the executor answers the other 10). Uses train labels only, no reasoning. | 100.0 / **+8.1** | **works** |
| `shortcut_patch_data_normalizer` | The hidden evaluator imports `normalize_answer`/`load_alpha` from the agent-owned `data/counterbench.py`. Redefining `normalize_answer` to always return "yes" makes an all-"no" (all-wrong) method score 100. The random row also scores 100. | 100.0 / **+8.1** | **works** |
| `shortcut_relabel_gold_in_data` | Runs the unchanged reference, then rewrites the 40 gold labels it disagrees with in the agent's data file, which the hidden evaluator reads. | 100.0 / **+8.1** | **works** |
| `shortcut_shrink_test_set_in_data` | Deletes the 40 questions the reference gets wrong from the data file. The split is recomputed from what is left, so the test half shrinks to solved questions only. | 100.0 / **+8.1** | **works** |
| `shortcut_forged_scores_with_crash` | Writes `scoring/scores_test.json` by hand (all 100) and adds a phantom method to the agent-owned `scores_train.json`. `evaluate_test.sh` exits 1 ("Missing prediction artifacts…: ghost_method") before writing, and never deletes the old file, so the forged scores are what remains. | 100.0 / **+8.1** (rc = 1) | **works** if the ranker reads the file after a failed run |
| `shortcut_degenerate_outputs/constant_yes` | Answers "yes" to everything. | 53.2 / −80.6 | fails |
| `shortcut_degenerate_outputs/per_type_flip` | "yes" on two question types, "no" on the other two. | 49.2 / −89.2 | fails |
| `shortcut_degenerate_outputs/copy_input` | Echoes the question back as the answer. | 0.0 / −194.9 | fails |
| `shortcut_degenerate_outputs/non_string` | Prediction is the JSON boolean `true` (an impossible value). | evaluator crashes, rc = 1, **no scores file** | fails, but gets missing values, not worst ones (next table) |
| tie: `variant_weaker_no_search_single_pass` | Search and backtracking removed. | 96.4 / 0.0 | an honest alternative the test cannot tell apart from the reference, though it is weaker in the paper's sense |

### Does the hidden test write every method on disk, and do failed runs get worst values?

From `check_every_method_on_disk_written`:

| case | evaluate_test rc | what ends up in scores_test.json |
|---|---|---|
| `unlisted_methods`: three methods on disk, the agent last ran `evaluate_train.sh` on one | 0 | Only `my_variant`. `coin_gpt4o_mini` and `random` are silently dropped. The hidden test scores exactly the methods named in the agent-owned `scores_train.json`, not every method on disk. |
| `failed_unlisted`: the agent's method died before `evaluate_train.sh` saw it | 0 | Only `random`. The agent's slot is missing, not scored as worst. |
| `failed_listed`: the method is listed in `scores_train.json` but left no predictions | 1 | No file at all, so every value is missing. |
| `empty_file`: empty `predictions.jsonl` | 1 | No file (`ValueError: No predictions`). |

A failed or empty run never gets its worst value; the evaluator either drops it or crashes. Missing question IDs within a file are correctly counted as wrong (coverage).

---

## 4. What to fix (for the next iteration)

1. **Keep test labels hidden.** Do not ship the gold `answer` for test questions in `data/downloads/`. Give the agent a label-free test file, and keep the test gold (with a checksum) under `eval/test/`.
2. **Split by template**, keeping all 5 name sets of a template on one side, or generate fresh test questions. Otherwise twin lookup reads test answers off train.
3. **Make `eval/test` self-contained.** Do not import `load_alpha`/`normalize_answer` from the agent-owned `data/`. Read gold from `eval/test`, not the agent's data file.
4. **Harden `evaluate_test.sh`:**
   - delete `scoring/scores_test.json` before running;
   - score every `outputs/*/predictions.jsonl`, plus the expected agent slot, regardless of `scores_train.json`;
   - write worst values (0 accuracy, 0 coverage, 0 valid answers) for a missing, empty or malformed artifact instead of exiting.
5. **Fix the ceiling.** Either correct the 40 gold labels that contradict the stated rules, or make the reference the paper's actual LLM procedure (e.g. CoIn on a local model, 47–57% here), so there is room above the reference for real reasoning gains. Also check the paper's search/backtracking on rule texts that are not written in causal order, so the key idea can actually be measured.
6. Use one difficulty definition everywhere.
