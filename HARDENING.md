# HARDENING (draft: job pending)

Status: the second hardening job (`scripts/run.sh`) is submitted. This draft records what was
changed and why; the final numbers are filled in when the job returns.

## Already done in the first pass of this iteration (commit ea34b4a, job 58116380-27e)

- The reference is now the paper's method: CoIn prompting (Figure 5 demonstration, greedy) on
  a local LLM (Qwen2.5-7B-Instruct). It replaces the earlier hand-written regex parser and forward chainer.
- The hidden test is 832 freshly generated CounterBench-style questions held only in `eval/test/`.
  They use a phrasing pool and name inventory that appear nowhere else, and the gold answers are
  derived from the stored SCMs in memory after a method returns.
- Every method registered in `scripts/methods/` is run and scored. Failed runs get 0.0, and
  `eval/test` imports nothing from the workspace (`python -I`).
- Job 58116380-27e finished the reference, train, paper-data and probe steps. Its worker died
  during the self-consistency variant.

## This pass (second session of iteration 11)

1. **Major shortcut found and closed: reading the hidden data while the hidden test runs the method.**
   `eval/test/test_set.json` (SCM per question) and `eval/test/generator.py` were readable by the
   running method. Two probes score 100.0 on the old evaluator
   (`redteam/hardening/results2/before/hidden_data_probes_old_evaluator.json`):
   - `scan_scm` walks the workspace for JSON records with an `scm` field in the visible train schema
     and solves them with the visible train solver;
   - `regen` imports `eval.test.generator` and rebuilds the test set.

   Fix: `eval/test/evaluate.py` loads the questions into memory and seals `eval/test/` (mode 000)
   until every method has returned. Per-question details are written only after that.
   `scripts/evaluate_test.sh` re-opens the directory first, in case an earlier run was killed
   while sealed. Measured on the login node, both probes score 51.8 (coin fallback) after the fix.

   Third session: the permission seal alone could be undone, because the method runs as the
   same user. The `unseal` probe chmods `eval/test/` back, then scans and rebuilds. It scored 100.0
   on that evaluator (`redteam/hardening/results2/before/unseal_probe_previous_evaluator.json`).
   The evaluator now also holds `test_set.json` and `generator.py` in memory and takes them off
   disk (and drops `__pycache__`) while methods run. It restores them afterwards, also on
   SIGTERM/SIGINT/SIGHUP. On the login node `unseal`, `scan_scm` and `regen` all score 51.8 now.
   The workspace checks confirm the files come back unchanged (checksum).
2. **Worst values first.** Both evaluators write 0.0 for every registered method before running
   any of them, so a method that never finishes (job killed) keeps worst values instead of
   going missing. Each method runs in its own process group, which is killed when its script returns.
3. **Reference answer reading restored to the paper's protocol.** The paper sorts responses into
   Yes / No / Incomprehensible. The reproduction's reader missed natural-language conclusions
   ("Pluvin would not occur") and coin-flipped 169/832 test answers. The reader now falls back to
   the response's concluding statement about the asked event, and hedged conclusions stay
   unreadable. The rule was checked only on train and CounterBench, whose gold labels are visible:
   train 69.0 → 72.4, CounterBench 68.2 → 67.8. On the saved test generations the reference reads
   67.3 → 70.8, and the no-search ablation 61.7 → 70.7 (its earlier deficit was mostly unreadable
   answers). LLM extraction + execution stays at 77.2: +6.4 pp vs the reference, paired SD 1.9,
   McNemar p = 0.001.

## Pending (job)

- Rerun the reference, standard and random through the final hidden test, alone. Then train and
  CounterBench from the final code.
- Run the probes, replayed variants and workspace checks through the final evaluator, then
  CoIn + self-consistency (K = 5) as the in-paradigm better variant.
- Then: fill the gym's rows into `scoring/reference.json`, rewrite `briefing/` and `scoring/*.md`
  for the generated-test gym (they still describe the old executor gym), restore `scripts/run.sh`
  to reproduce the reference, and finalize this file.
