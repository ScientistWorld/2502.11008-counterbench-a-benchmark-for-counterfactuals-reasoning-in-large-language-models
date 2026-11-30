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
