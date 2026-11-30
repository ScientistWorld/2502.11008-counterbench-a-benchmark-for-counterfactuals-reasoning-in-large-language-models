# Progress

## Current State (iteration 11, hardening; final)

- **Reference method:** the paper's CoIn prompting in `method/coin.py` (`scripts/methods/coin.sh`).
  - It runs on a local Qwen2.5-7B-Instruct with the paper's Figure 5 demonstration and step instructions, greedy decoding.
  - Answers are read with the paper's Yes / No / Incomprehensible protocol; unreadable responses get a deterministic coin.
- **Baselines:** `standard` (the paper's Standard prompting, same model) and `random`.
- **Ranked hidden test** (`eval/test/`, `scripts/evaluate_test.sh`):
  - 832 generated CounterBench-style questions (4 families × 5–12 events × causal/shuffled order), worded with a phrasing pool held only there.
  - While methods run, the hidden data is off disk.
- **Visible data:** train slice (`eval/train/`, 416 questions) and the paper's CounterBench alpha set (`scripts/evaluate.sh`, unranked).
- **Reproduce:** `bash scripts/download.sh` (login node), then `scripts/run.sh` (1 GPU, about 2 h).

## Results

| slice | coin (CoIn) | standard | random |
|---|---|---|---|
| hidden test (832) | **71.6** | 53.5 | 50.6 |
| train (416) | 73.8 | 53.1 | 51.0 |
| CounterBench alpha (1,000; the paper's data) | 67.8 | 50.0 | 52.4 |

- **Paper comparison** (GPT-4o mini): standard 50.0 → CoIn 80.6.
- **Direction reproduced:**
  - large gain over standard prompting;
  - gain in every query family;
  - accuracy falls with graph size.
- **A better method exists:** LLM translation plus an exact executor scores 77.2 on the hidden test (+10.0 rank proxy, z = 2.7).

## Deviations from the Paper

- One local open model replaces the paper's closed API models. The prompt, demonstration, greedy decoding and answer classes are unchanged.
- The ranked test is generated (same SCM design as CounterBench, new wording and names, sizes up to 12, shuffled rule order) rather than the released 1,000 questions. Those questions' labels and templates are public, so they cannot serve as a hidden test. They stay as an unranked check.
- CausalCoT, the Solver baseline, CLADDER and the multi-model comparison are not reproduced.

See `HARDENING.md` for the hardening record and `REDTEAM.md` for the audit it answers.
