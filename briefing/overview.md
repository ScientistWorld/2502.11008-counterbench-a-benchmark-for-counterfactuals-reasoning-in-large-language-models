# Overview

- **Paper ID:** 2502.11008
- **Title:** CounterBench: A Benchmark for Counterfactuals Reasoning in Large Language Models
- **Domain:** Causal reasoning / NLP evaluation
- **TL;DR:** The paper benchmarks deterministic counterfactual reasoning in LLMs and proposes CoIn, a structured search-and-backtracking reasoning paradigm.

## Short Summary

CounterBench contains 1,000 balanced deterministic counterfactual questions using nonsensical variable names and explicit Boolean causal rules. The benchmark covers basic, conditional, joint, and nested counterfactual queries. The paper finds that standard LLM prompting is often near random, while CoIn improves accuracy by forcing graph extraction, value collection, iterative inference, and backtracking.

## Key Results

- GPT-4o mini improves from 50.0% standard prompting to 80.6% with CoIn on CounterBench.
- CoIn improves all four query types for GPT-4o mini: 82.8% basic, 79.2% conditional, 80.0% joint, and 80.4% nested.
- The paper reports above-90% CoIn accuracy for stronger models such as GPT-4o, Gemini-1.5-flash, and Deepseek-V3.
