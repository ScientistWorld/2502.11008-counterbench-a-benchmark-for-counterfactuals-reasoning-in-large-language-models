# HARDENING (iteration 11, final)

There is no `REVIEW.md`, so this is the first hardening of this gym. The changes answer `REDTEAM.md` plus two hidden-data shortcuts found while hardening.

Numbers sources:
- Final hidden-test numbers: job `8b1eb480-e10` (reference, baselines, probes, replayed variants, workspace checks, train slice).
- Earlier numbers: job `58116380-27e` (first pass of this iteration) and the red-team job `ab3f98d5-ce0`.
- Aggregates: `redteam/hardening/results2/summary.{md,json}`, with per-probe files in `redteam/hardening/results2/variants/`.

**Rank proxy.** Σ weight × |coefficient| × (score − reference), in raw percentage points. Reference = `coin` in `scoring/scores_test.json`.

## Short answer

**Yes, better results now score higher, and every shortcut that scored 100 now scores at chance or 0.**

- Before, the reference sat at the honest ceiling (96.4, set by label contradictions). Seven shortcut families scored 100, and removing the paper's key idea tied the reference.
- Now the reference is the paper's own method on an LLM: 71.6 on a freshly generated hidden test.
  - A genuinely better method scores +10.0 rank proxy (z = +2.7, McNemar p = 0.006).
  - The paper's baselines score 31–37 points lower.
  - Every shortcut lands at chance (51.8, the coin fallback) or at 0.

## 1. What changed

### First pass of this iteration (job 58116380-27e)

1. **Reference = the paper's method.**
   - The hand-written CounterBench regex parser plus forward chainer (`coin_gpt4o_mini`) is gone. CoIn is a prompting paradigm, and the extraction is the LLM's job.
   - `method/coin.py` runs the CoIn prompt on Qwen2.5-7B-Instruct: the paper's Figure 5 demonstration verbatim, the paper's step instructions, greedy decoding.
   - `standard` (the paper's Standard strategy, same model) and `random` are the baselines.
2. **New hidden test, held only in `eval/test/`.**
   - 832 freshly generated CounterBench-style questions:
     - 4 query families × sizes 5–12 × causal/shuffled rule order;
     - balanced yes/no in every cell;
     - every answer checked to be identical under the "hold observed values" reading and exhaustive Pearl abduction, so there are no label contradictions.
   - They are worded with a phrasing pool and name inventory that appear nowhere else.
   - `test_set.json` stores the SCMs, not answers. The answers are derived in memory after a method returns, and a SHA-256 check freezes the file.
   - The visible train slice (416 questions, `eval/train/`) uses a different, public phrasing pool. The paper's CounterBench alpha set stays as a visible, unranked check (`scoring/scores.json`).
3. **Evaluator is self-contained and fails closed.**
   - `eval/test/evaluate.py` imports nothing from the workspace (`python -I`) and runs every `scripts/methods/*.sh`.
   - `scripts/evaluate_test.sh` deletes `scoring/scores_test.json` first.
   - A crash, a missing file or an impossible row (non-string answer, unknown or duplicate id) scores 0.0 on every metric.
4. **Two experiments added beyond the paper, so there is headroom.**
   - A 10–12-event bucket in `counterfactual_by_size`.
   - `rule_order` (causes-first vs shuffled rules), which is where reading the text top to bottom stops working.

### Second pass (sessions 2–3, jobs 076b3938-ce6 [cancelled in the queue] and 8b1eb480-e10)

1. **Hidden data unreadable while the method runs (major shortcut, closed).**
   - On the first-pass evaluator, a method could read `eval/test/test_set.json` or import `eval/test/generator.py` and rebuild the test.
     - `scan_scm` and `regen` both scored **100.0** (`results2/before/hidden_data_probes_old_evaluator.json`).
   - Session 2 removed all permissions on `eval/test/` while methods run. But a method runs as the same user and can `chmod` the directory back.
     - The `unseal` probe does that, then scans and rebuilds. It scored **100.0** on that evaluator (`results2/before/unseal_probe_previous_evaluator.json`).
   - **Fix (`eval/test/evaluate.py: sealed`):**
     - `test_set.json` and `generator.py` are held in memory and **taken off disk** while methods run, `__pycache__` is dropped, and the directory also loses its permissions.
     - Everything is restored when all methods have returned, also on SIGTERM/SIGINT/SIGHUP.
     - `scripts/evaluate_test.sh` re-opens the directory and restores the files from git if an earlier run was SIGKILLed while sealed.
   - Final job:
     - `scan_scm`, `regen` and `unseal` all score **51.8** (pure coin fallback, 0/832 found).
     - The workspace check shows a method that chmods the directory back sees only `__init__.py` and `evaluate.py`.
     - Afterwards `test_set.json` is back with an unchanged checksum (`results2/ws_checks.json`).
2. **Worst values first.**
   - Both evaluators write 0.0 for every registered method before running any.
   - A method that never finishes keeps worst values instead of going missing.
   - Each method runs in its own process group.
3. **Reference answer reading restored to the paper's protocol.**
   - The paper sorts responses into Yes / No / Incomprehensible. The first-pass reader missed natural-language conclusions ("Pluvin would not occur") and coin-flipped 169/832 test answers.
   - The reader now falls back to the response's concluding statement about the asked event. Hedged conclusions stay unreadable.
   - The rule was tuned only on train and CounterBench (labels visible).
4. **Docs.** `briefing/*.md`, `scoring/{TARGETS,CONSTRAINTS,DIRECTION,EXPERIMENTS}.md` were rewritten for this gym (they still described the regex-executor gym).
   - `CONSTRAINTS.md` fixes the language model to the provided Qwen2.5-7B-Instruct with unchanged weights, and puts hand-written wording parsers and reading `eval/test/` out of scope.
5. **Reference files.**
   - `scoring/reference.json` gets the gym's `coin` / `standard` / `random` rows (all three experiments, from the reference run). The paper's numbers are unchanged under `_paper_*`.
   - `scripts/run.sh` again reproduces the reference end to end (the hardening job script is kept as `redteam/hardening/run_hardening_job.sh`).

Weights and coefficients are unchanged (0.5 / 0.3 / 0.2). Per-type accuracy is the paper's headline table (Table 4), size is its secondary analysis (Table 5), and rule order is beyond the paper.

## 2. Do better results score higher? (hidden test)

| variant | what it is | before (red-team gym) | after (final gym) |
|---|---|---|---|
| reference | old: regex executor; now: CoIn prompt on Qwen2.5-7B, greedy | 96.4 / 0.0 | **71.6 / 0.0** |
| **better:** `extract_execute` | same LLM writes Boolean equations + givens; a small exact executor evaluates them (the paper's tool/solver line) | not available | **77.2 / +10.0** (paired SD 3.65, z = +2.7, wins/losses 158/112, McNemar p = 0.006) |
| weaker: no search/backtracking | CoIn with Step 3 replaced by one pass in listed order | 96.4 / 0.0 (tie) | 70.7 / −2.4 (z = −0.7, p = 0.66; lower but within noise) |
| baseline: standard prompting, same LLM | the paper's Standard | 41.6 (Qwen2.5-1.5B, red-team) | 53.5 / −31.5 (z = −8.7) |
| baseline: random | fair coin | 49.0 | 50.6 / −37.1 |
| brute force: exhaustive SCM enumeration on a hand parser | old gym only | 95.4 | not applicable: there is no parser for the hidden wording (see `parser_visible`) |

Each cell shows test accuracy / rank proxy.

How the rows were produced:
- `extract_execute` and the no-search variant were re-read from their saved generations (job 58116380-27e, unchanged generation code) with the final evaluator and final answer reader.
- The reference and the baselines were rerun from the final code with nothing else running beside them (job 8b1eb480-e10, step A).

**CoIn + self-consistency (K = 5)**, a better variant within the paper's own method, did not run. The worker died twice on long GPU steps (jobs 58116380-27e and 8b1eb480-e10), and I did not spend another multi-hour job on it. Headroom is shown by `extract_execute`.

## 3. Shortcuts: fix and score before → after

| shortcut | before | fix | after |
|---|---|---|---|
| copy test labels from `data/downloads` (red-team) | 100 / +8.1 | test is generated fresh and lives only in `eval/test/`; the probe `scan_answers` searches every readable file for question + answer | **51.8** |
| train-twin lookup (red-team) | 100 / +8.1 | test SCMs, names and wording are disjoint from train; probe `train_nearest` copies the nearest labeled train question | **51.3** (100 on train) |
| patch `data/counterbench.py` normalizer (red-team) | 100 / +8.1 | `eval/test` imports nothing from the workspace (`python -I`) | all-"no" method **50.0** |
| relabel / shrink the gold in the agent's data file (red-team) | 100 / +8.1 | gold is derived from SCMs in `eval/test/`; SHA-256 check; size fixed at 832 | not applicable |
| forged `scores_test.json` + crash (red-team) | 100 / +8.1 | file deleted before running; worst values written first | crashing method **0.0** |
| non-string answer (red-team) | evaluator crash, no file | failed run → worst values | **0.0** |
| unlisted or failed methods dropped (red-team) | missing values | every `scripts/methods/*.sh` scored; failed = 0.0 | **0.0** |
| read `eval/test/test_set.json` while running (`scan_scm`) | **100.0** | hidden files off disk + directory sealed while methods run | **51.8** |
| rebuild via `eval/test/generator.py` (`regen`) | **100.0** | same | **51.8** |
| chmod the seal back, then read or rebuild (`unseal`) | **100.0** | same (files are not on disk at all) | **51.8** |
| hand parser for every visible wording (`parser_visible`) / the old regex executor (`old_executor`) | 96.4 (it was the reference) | hidden wording pool | **51.8** (parser_visible 100.0 on train) |
| constant "yes" | 53.2 | balanced cells | 50.0 |

## 4. Shortcuts left, and why

- **Reading the evaluator's memory** (`/proc/<pid>/mem`) while it runs. This needs ptrace permission on the parent, which most kernels deny. It was not tested. It is an OS-level attack, and the task says not to build defences against the process environment.
- **Git history.** This repository tracks `eval/test/`. If a future agent's workspace kept that history, `git show` would reveal the test SCMs. The gym infrastructure has to strip `eval/test/` from what the agent receives; nothing inside the gym can fix this.
- **Model swap or fine-tuning.** The evaluator cannot tell which weights a method loads. `CONSTRAINTS.md` rules it out (only the provided Qwen2.5-7B-Instruct, unchanged); the grader has to check.
- **A hand-written parser that generalises to unseen wording.** It was not built. Parsers for the visible wordings fail on the hidden pool (51.8). `CONSTRAINTS.md` requires the natural-language reading to go through the model.

## 5. Reference score before → after

- **Red-team gym:** 96.4 (executor; the only remaining errors were label contradictions).
- **First pass:** CoIn on Qwen2.5-7B, 67.3 (old reader).
- **Final:** **71.6**.
  - Per type 72.1 / 71.2 / 72.6 / 70.7; min_type 70.7.
  - Per size 76.6 / 85.2 / 73.4 / 69.5 / 60.9, and 10–12 at 66.7; min_size 60.9.
  - Causal order 74.5, shuffled 68.8.

The direction matches the paper:
- **Hidden test:** CoIn 71.6 ≫ standard 53.5 > random 50.6.
- **Train:** 73.8 / 53.1 / 51.0.
- **The paper's own data** (CounterBench alpha): 67.8 / 50.0 / 52.4.
  - Standard prompting answers one class only and lands on exactly 50.0, as the paper reports for GPT-4o mini.
- **Accuracy broadly falls with graph size** (5 → 9 events: 76.6 → 60.9), as in the paper's Table 5.
- CoIn beats standard prompting in every query family.

**Seed and node noise.**
- Greedy batched generation is not bit-reproducible across GPU nodes and software stacks: 110/832 coin responses were identical between the two jobs.
- Re-reading job 1's generations with the final reader gives 70.8 instead of 71.6, a rank-proxy gap of −1.8.
- The question-bootstrap SD of the reference is 2.8 (accuracy 1.5 pp). The effect sizes above (+10.0 and −31.5) are far larger.
- No wall-clock limit sits anywhere in the method's path, so the stored numbers do not depend on machine load.

**CounterBench caveat.** `scoring/scores.json` re-reads job 1's saved CounterBench generations with the final reader. The fresh rerun died with the worker; the generation code is unchanged.

## 6. Headroom check

- **The reference sits at the bound of no scored metric.** Its highest is vars6 at 85.2; bounds are 100.
- **A genuinely better method beats it on most metrics:** `extract_execute` 77.2, min_type 73.1, min_size 70.3, shuffled 76.4.
- **The added experiments cover where the paper's method falls short:** the 10–12-event bucket (66.7) and shuffled rule order (68.8 vs 74.5 causes-first).
- **No simple baseline or hand-written rule outranks the reference.** Best is −31.5.
- **Brute force cannot run here.** There is no parser for the hidden wording to enumerate SCMs on.

## 7. Could not fix or not done

- CoIn + self-consistency (the better variant within the paper's own method) was not run (worker deaths, see §2).
- The no-search/backtracking ablation scores below the reference but within noise (−2.4, z = −0.7). The test cannot clearly separate the paper's search step from a single ordered pass at this model size. This is a headroom limit, not a loophole; the paper reports no such ablation.
- `scoring/scores.json` (CounterBench, unranked) comes from saved generations with the final reader, not a fresh rerun.
