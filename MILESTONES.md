# Reproduction Milestones

**Current: core_claim**

## Progress Log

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

## Stop Justification
- Completed at milestone `core_claim`; the packaged environment includes data download, method, baseline, evaluation, scoring, and reproduction scripts.
